import streamlit as st
import os
import sys
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# Load environment variables
load_dotenv()

# Fix import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from models.llm import get_chatgroq_model

# DATABASE
def init_db():
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        phone TEXT,
        booking_type TEXT,
        date TEXT,
        time TEXT,
        status TEXT,
        created_at TEXT
    )
    """)
    conn.commit()
    conn.close()

# HELPER FUNCTIONS
def is_booking_intent(text):
    keywords = ["book", "appointment", "schedule", "meeting", "consult"]
    return any(k in text.lower() for k in keywords)

def get_chat_response(chat_model, messages, system_prompt):
    try:
        formatted_messages = [SystemMessage(content=system_prompt)]

        for msg in messages:
            if msg["role"] == "user":
                formatted_messages.append(HumanMessage(content=msg["content"]))
            else:
                formatted_messages.append(AIMessage(content=msg["content"]))

        response = chat_model.invoke(formatted_messages)
        return response.content
    except Exception as e:
        return f" LLM Error: {str(e)}"

def instructions_page():
    """Instructions and setup page"""
    st.title("The Chatbot Blueprint")
    st.markdown("Welcome! Follow these instructions to set up and use the chatbot.")
    
    st.markdown("""
    ## 🔧 Installation
                
    
    First, install the required dependencies: (Add Additional Libraries base don your needs)
    
    ```bash
    pip install -r requirements.txt
    ```
    
    ## API Key Setup
    
    You'll need API keys from your chosen provider. Get them from:
    
    ### OpenAI
    - Visit [OpenAI Platform](https://platform.openai.com/api-keys)
    - Create a new API key
    - Set the variables in config
    
    ### Groq
    - Visit [Groq Console](https://console.groq.com/keys)
    - Create a new API key
    - Set the variables in config
    
    ### Google Gemini
    - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
    - Create a new API key
    - Set the variables in config
    
    ## 📝 Available Models
    
    ### OpenAI Models
    Check [OpenAI Models Documentation](https://platform.openai.com/docs/models) for the latest available models.
    Popular models include:
    - `gpt-4o` - Latest GPT-4 Omni model
    - `gpt-4o-mini` - Faster, cost-effective version
    - `gpt-3.5-turbo` - Fast and affordable
    
    ### Groq Models
    Check [Groq Models Documentation](https://console.groq.com/docs/models) for available models.
    Popular models include:
    - `llama-3.1-70b-versatile` - Large, powerful model
    - `llama-3.1-8b-instant` - Fast, smaller model
    - `mixtral-8x7b-32768` - Good balance of speed and capability
    
    ### Google Gemini Models
    Check [Gemini Models Documentation](https://ai.google.dev/gemini-api/docs/models/gemini) for available models.
    Popular models include:
    - `gemini-1.5-pro` - Most capable model
    - `gemini-1.5-flash` - Fast and efficient
    - `gemini-pro` - Standard model
    
    ## How to Use
    
    1. **Go to the Chat page** (use the navigation in the sidebar)
    2. **Start chatting** once everything is configured!
    
    ## Tips
    
    - **System Prompts**: Customize the AI's personality and behavior
    - **Model Selection**: Different models have different capabilities and costs
    - **API Keys**: Can be entered in the app or set as environment variables
    - **Chat History**: Persists during your session but resets when you refresh
    
    ## Troubleshooting
    
    - **API Key Issues**: Make sure your API key is valid and has sufficient credits
    - **Model Not Found**: Check the provider's documentation for correct model names
    - **Connection Errors**: Verify your internet connection and API service status
    
    ---
    
    Ready to start chatting? Navigate to the **Chat** page using the sidebar! 
    """)

def chat_page():
    st.title("🤖 AI ChatBot")

    system_prompt = "You are a helpful AI assistant."

    # Initialize LLM safely
    try:
        chat_model = get_chatgroq_model()
    except Exception:
        chat_model = None

    if not chat_model:
        st.info("🔧 No API keys found. Booking flow works without LLM.")

    # Initialize session state
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "booking_step" not in st.session_state:
        st.session_state.booking_step = 0

    if "booking_data" not in st.session_state:
        st.session_state.booking_data = {}

    # Show chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    prompt = st.chat_input("Type your message here...")

    if not prompt:
        return

    # User message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # BOOKING FLOW
    if is_booking_intent(prompt) and st.session_state.booking_step == 0:
        reply = "Sure! May I have your full name?"
        st.session_state.booking_step = 1

    elif st.session_state.booking_step == 1:
        st.session_state.booking_data["name"] = prompt
        reply = "Please provide your email address."
        st.session_state.booking_step = 2

    elif st.session_state.booking_step == 2:
        st.session_state.booking_data["email"] = prompt
        reply = "Your phone number?"
        st.session_state.booking_step = 3

    elif st.session_state.booking_step == 3:
        st.session_state.booking_data["phone"] = prompt
        reply = "Preferred appointment date (YYYY-MM-DD)?"
        st.session_state.booking_step = 4

    elif st.session_state.booking_step == 4:
        st.session_state.booking_data["date"] = prompt
        reply = "Preferred time?"
        st.session_state.booking_step = 5

    elif st.session_state.booking_step == 5:
        st.session_state.booking_data["time"] = prompt
        reply = f"""
Please confirm your booking:

Name: {st.session_state.booking_data['name']}
Email: {st.session_state.booking_data['email']}
Phone: {st.session_state.booking_data['phone']}
Date: {st.session_state.booking_data['date']}
Time: {st.session_state.booking_data['time']}

Type **CONFIRM** to proceed.
"""
        st.session_state.booking_step = 6

    elif st.session_state.booking_step == 6 and prompt.lower() == "confirm":
        conn = sqlite3.connect("bookings.db")
        c = conn.cursor()

        c.execute("""
        INSERT INTO bookings (name,email,phone,booking_type,date,time,status,created_at)
        VALUES (?,?,?,?,?,?,?,?)
        """, (
            st.session_state.booking_data["name"],
            st.session_state.booking_data["email"],
            st.session_state.booking_data["phone"],
            "Doctor Appointment",
            st.session_state.booking_data["date"],
            st.session_state.booking_data["time"],
            "Confirmed",
            datetime.now().isoformat()
        ))

        conn.commit()
        conn.close()

        reply = "✅ Booking confirmed successfully!"
        st.session_state.booking_step = 0
        st.session_state.booking_data = {}

    # NORMAL CHAT (LLM)
    else:
        if chat_model:
            reply = get_chat_response(chat_model, st.session_state.messages, system_prompt)
        else:
            reply = "ℹ️ You can book appointments. LLM will work once API key is added."

    # Assistant reply
    with st.chat_message("assistant"):
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})

# MAIN
def main():
    st.set_page_config(
        page_title="AI Booking ChatBot",
        page_icon="🤖",
        layout="wide"
    )

    init_db()

    with st.sidebar:
        st.title("Navigation")
        page = st.radio("Go to:", ["Chat", "Instructions"])

        st.divider()
        st.subheader("Admin Dashboard")
        if st.button("View Bookings"):
            conn = sqlite3.connect("bookings.db")
            df = conn.execute("SELECT * FROM bookings").fetchall()
            conn.close()
            st.write(df)

        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.rerun()

    if page == "Chat":
        chat_page()
    else:
        instructions_page()

if __name__ == "__main__":
    main()