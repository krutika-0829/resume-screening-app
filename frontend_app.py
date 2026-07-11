import streamlit as st
import requests
import os
import time
import jwt as pyjwt
from dotenv import load_dotenv
from supabase import create_client
from streamlit_cookies_manager import EncryptedCookieManager

BASE_URL = "https://krutika-2908-resume-screening.hf.space"

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_ANON_KEY")
)
 


cookies = EncryptedCookieManager(
    prefix="resume_app/",
    password=os.getenv("COOKIE_PASSWORD", "change-this-to-a-real-secret"),
)

if not cookies.ready():
    st.stop()




if "access_token" not in st.session_state:
    if cookies.get("access_token") and cookies.get("refresh_token"):
        st.session_state["access_token"] = cookies.get("access_token")
        st.session_state["refresh_token"] = cookies.get("refresh_token")
        st.session_state["user_id"] = cookies.get("user_id")


 
st.set_page_config(
    page_title="Resume AI System",
    layout="wide"
)
 
st.title("AI Resume Screening System")
 
menu = st.sidebar.selectbox(
    "Select Feature",
    [
        "Upload Resumes",
        "Ask Questions",
        "Job Description Matching",
        "Clear All Resumes"
    ]
)
 


def ensure_valid_session():
    """Only refreshes the token if it's actually close to expiring — 
    not on every single rerun, to avoid refresh-token rotation issues."""
    token = st.session_state.get("access_token")
    if not token:
        return

    try:
        payload = pyjwt.decode(token, options={"verify_signature": False})
        exp = payload.get("exp", 0)
    except Exception:
        exp = 0

    # still valid for more than 60 seconds — do nothing
    if exp - time.time() > 60:
        return

    try:
        session = supabase.auth.refresh_session(st.session_state["refresh_token"])
        st.session_state["access_token"] = session.session.access_token
        st.session_state["refresh_token"] = session.session.refresh_token

        cookies["access_token"] = session.session.access_token
        cookies["refresh_token"] = session.session.refresh_token
        cookies.save()
    except Exception as e:
        st.error(f"Session refresh failed: {e}")
        st.session_state.clear()
        cookies["access_token"] = ""
        cookies["refresh_token"] = ""
        cookies.save()
        st.rerun()



def signup_ui():
    st.subheader("Sign Up")
    email = st.text_input("Email", key="signup_email")
    password = st.text_input("Password", type="password", key="signup_password")

    if st.button("Sign Up"):
        try:
            response = supabase.auth.sign_up({"email": email, "password": password})
            st.success("Signup successful!.")
        except Exception as e:
            st.error(f"Signup failed: {e}")



def login_ui():
    st.subheader("Login")
    email = st.text_input("Email", key="login_email")
    password = st.text_input("Password", type="password", key="login_password")

    if st.button("Login"):
        try:
            response = supabase.auth.sign_in_with_password({"email": email, "password": password})
            
            
            st.session_state["access_token"] = response.session.access_token
            st.session_state["refresh_token"] = response.session.refresh_token
            st.session_state["user_id"] = response.user.id

            cookies["access_token"] = response.session.access_token
            cookies["refresh_token"] = response.session.refresh_token
            cookies["user_id"] = response.user.id
            cookies.save()

            st.success("Logged in!")
            st.rerun()
        except Exception as e:
            st.error(f"Login failed: {e}")



if "access_token" not in st.session_state:
    tab1, tab2 = st.tabs(["Login", "Sign Up"])
    with tab1:
        login_ui()
    with tab2:
        signup_ui()
    st.stop()   # don't render anything below until logged in

ensure_valid_session()

# --- everything below only runs if logged in ---
st.write(f"Logged in as user: {st.session_state['user_id']}")


token = st.session_state["access_token"]
if menu == "Upload Resumes":

  
    st.header("Upload PDF Resumes")
    

    uploaded_files = st.file_uploader(
        "Choose PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )
 
    if st.button("Upload Resumes"):

      if uploaded_files:

        files = []
        for file in uploaded_files:
            files.append(("files",(file.name,file,"application/pdf")))

        try:
                response = requests.post(
                    f"{BASE_URL}/upload_resume",
                    headers={"Authorization": f"Bearer {token}"},
                    files=files
                )

               
               
                data = response.json()

                

                if response.status_code == 200:
                    st.success(data["message"])

                if data.get("security_warning"):
                   st.warning(data["security_warning"])

        except Exception as e:
                st.error(f"Error: {e}")

      else:
        st.warning("Please upload at least one PDF file")

 
 

elif menu == "Ask Questions":
 
    st.header("Ask Questions About Candidates")
 
    query = st.text_area(
        "Enter your question",
        placeholder="Example: What are Michelle Lopez's design skills?"
    )
 
    if st.button("Get Answer"):
 
        if query.strip() != "":
 
            payload = {"query": query}
 
            try:
                response = requests.post(
                    f"{BASE_URL}/query",
                    headers={"Authorization": f"Bearer {token}"},
                    json=payload
                )

              
                data = response.json()
 
                if response.status_code == 200:
                    st.subheader("Answer")
                    st.write(data.get("Answer", data))
 
                else:
                    st.error(data.get("detail", "Something went wrong"))
 
            except Exception as e:
                st.error(f"Error: {e}")
 
        else:
            st.warning("Please enter a question")
 
 


elif menu == "Job Description Matching":

 
    st.header("Resume Matching By Job Description")
 
    jd = st.text_area(
        "Enter Job Description",
        height=250,
        placeholder="Paste the job description here..."
    )
 
    if st.button("Match Candidates"):
 
        if jd.strip() != "":
 
            payload = {"job_description": jd}
 
            try:
                response = requests.post(
                    f"{BASE_URL}/resume-match",
                    headers={"Authorization": f"Bearer {token}"},
                    json=payload
                )
 
                data = response.json()
 
                if response.status_code == 200:
 
                    matches = data.get("matches", [])
 
                    if not matches:
                        st.warning("No matching candidates found!")
                    else:
                        st.subheader(f"Top {len(matches)} Matching Candidates")
 
                        for i, match in enumerate(matches):
                            with st.expander(f"#{i+1} {match['name']} — Score: {match['score']}"):
                                st.write(f"**Role:** {match['role']}")
                                st.write(f"**Skills:** {', '.join(match['skills']) if match['skills'] else 'N/A'}")
                                st.write(f"**Match Score:** {match['score']}")
 
                else:
                    st.error(data.get("detail", "Something went wrong"))
 
            except Exception as e:
                st.error(f"Error: {e}")
 
        else:
            st.warning("Please enter a job description")




elif menu == "Clear All Resumes":
    st.header("Clear All Resumes")
    
    st.warning("⚠️ This will delete ALL resumes from the database!")
    
    if st.button("🗑️ Clear All Resumes"):
       response = requests.delete(f"{BASE_URL}/clear", headers={"Authorization": f"Bearer {token}"})
       data = response.json()
       if response.status_code == 200:
            if data["message"] == "No resumes to clear!":
                st.info("No resumes found in database!")
            else:
                st.success("All resumes cleared!")



if st.button("Logout"):
    supabase.auth.sign_out()
    for key in ["access_token", "refresh_token", "user_id"]:
        st.session_state.pop(key, None)
    cookies["access_token"] = ""
    cookies["refresh_token"] = ""
    cookies["user_id"] = ""
    cookies.save()
    st.rerun()               