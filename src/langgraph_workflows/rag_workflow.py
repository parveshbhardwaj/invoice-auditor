from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Tuple
from langchain_core.documents import Document
from langchain_cohere import ChatCohere
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import BaseMessage
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from dotenv import load_dotenv

load_dotenv()

from src.agents.rag_agents.retrieval_agent import retrieve_documents
from src.agents.rag_agents.rerank_agent import rerank_documents
from src.agents.rag_agents.generation_agent import generate_answer
from src.agents.rag_agents.reflection_agent import reflect_on_answer
from src.agents.rag_agents.casual_generation_agent import generate_casual_answer

# Define the state for the RAG workflow
class RAGState(TypedDict):
    question: str
    documents: List[Document]
    generation: str
    reflection_outcome: str
    # chat_history: List[Tuple[str, str]] # New field for chat history
    chat_history: List[BaseMessage]

class RAGWorkflow:
    def __init__(self):
        print("Initializing Advanced RAG Workflow with Memory.")
        self.workflow = self._build_workflow()
        # Initialize memory here to be managed by the workflow instance
        # self.memory = ConversationSummaryBufferMemory(
        #     llm=ChatCohere(model='command-a-03-2025'),
        #     max_token_limit=800,
        #     return_messages=True
        # )
        self.store = {}

    def _build_workflow(self) -> StateGraph:
        """Builds the LangGraph RAG workflow with a router, reranking, and reflection."""
        
        # --- Router Agent ---
        router_prompt = PromptTemplate(
            template="""
            You are an expert at routing a user question to a vectorstore or to a general-purpose AI.
            Use the vectorstore for questions that are specifically about invoices, their status, or their contents.
            For all other questions, including casual conversation, greetings, or questions about the chatbot itself, use the general-purpose AI.
            
            Given the previous conversation history and the new user question, give a single-word response: 'vectorstore' or 'general'.

            Chat History: {chat_history}
            Question: {question}
            """,
            input_variables=["question", "chat_history"],
        )
        llm = ChatCohere(model='command-a-03-2025', temperature=0)
        question_router = router_prompt | llm | StrOutputParser()

        # --- Workflow Graph ---
        workflow_builder = StateGraph(RAGState)

        # Add nodes
        workflow_builder.add_node("retrieve", retrieve_documents)
        workflow_builder.add_node("rerank", rerank_documents)
        workflow_builder.add_node("generate_rag_answer", generate_answer)
        workflow_builder.add_node("reflect", reflect_on_answer)
        workflow_builder.add_node("generate_casual_answer", generate_casual_answer)

        # Define edges
        
        async def route_question(state: RAGState):
            """Routes the question to either the RAG pipeline or the casual generator."""
            print("Routing question with history...")
            question = state.get("question")
            history = state.get("chat_history", [])
            route = question_router.invoke({"question": question,"chat_history": history})
            print(f"Router decision: {route}")
            if 'vectorstore' in route.lower():
                return "retrieve"
            else:
                return "generate_casual_answer"

        workflow_builder.set_conditional_entry_point(
            route_question,
            {
                "retrieve": "retrieve",
                "generate_casual_answer": "generate_casual_answer",
            },
        )
        
        # Define edges
        workflow_builder.add_edge("retrieve", "rerank")
        workflow_builder.add_edge("rerank", "generate_rag_answer")
        workflow_builder.add_edge("generate_rag_answer", "reflect")
        workflow_builder.add_edge("generate_casual_answer", END) # Casual answers don't need reflection

        def after_reflection(state: RAGState):
            if state.get("reflection_outcome") == "Approve":
                return "end"
            else:
                print("Reflection failed. The retrieved documents were not relevant.")
                state["generation"] = "I couldn't find a relevant answer in the available documents. Please try rephrasing your question."
                return "end"

        workflow_builder.add_conditional_edges(
            "reflect",
            after_reflection,
            {"end": END}
        )

        # return workflow_builder.compile()

        # Compile the graph
        compiled_graph = workflow_builder.compile()

        # Wrap the graph with RunnableWithMessageHistory
        # This wrapper manages saving the input/output to history automatically
        def get_session_history(session_id: str) -> ChatMessageHistory:
            if session_id not in self.store:
                self.store[session_id] = ChatMessageHistory()
            return self.store[session_id]

        rag_with_history = RunnableWithMessageHistory(
            compiled_graph,
            get_session_history,
            input_messages_key="question", 
            history_messages_key="chat_history", 
            output_messages_key="generation" 
        )
        
        return rag_with_history