import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

from database import (
    init_db, save_job, save_candidates,
    get_jobs, get_candidates_for_job, delete_job
)
from resume_parser import (
    extract_resume_text, extract_email,
    extract_phone, extract_candidate_name
)
from matcher import rank_resumes

# ============================================
# PAGE CONFIG
# ============================================
st.set_page_config(
    page_title="Smart Resume Shortlister",
    page_icon="📄",
    layout="wide"
)

# ============================================
# CUSTOM CSS
# ============================================
st.markdown("""
<style>
  .strong-match {
    background: #14532d33;
    border-left: 4px solid #22c55e;
    padding: 10px 14px;
    border-radius: 4px;
  }
  .moderate-match {
    background: #78350f33;
    border-left: 4px solid #f59e0b;
    padding: 10px 14px;
    border-radius: 4px;
  }
  .weak-match {
    background: #7f1d1d33;
    border-left: 4px solid #ef4444;
    padding: 10px 14px;
    border-radius: 4px;
  }
</style>
""", unsafe_allow_html=True)

# Init database
init_db()

# ============================================
# SIDEBAR — JOB SELECTION / HISTORY
# ============================================
st.sidebar.title("📋 Job Postings")

jobs = get_jobs()
job_titles = ["+ Create New Job"] + [
    f"{j['title']} (#{j['id']})" for j in jobs
]

selected = st.sidebar.selectbox("Select or create a job", job_titles)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Create a job description, then upload resumes to "
    "get an instantly ranked shortlist."
)

# ============================================
# HEADER
# ============================================
st.title("📄 Smart Resume Shortlister")
st.markdown(
    "*ML-powered resume ranking — TF-IDF similarity + "
    "skill matching*"
)

# ============================================
# CREATE NEW JOB FLOW
# ============================================
if selected == "+ Create New Job":

    st.subheader("1️⃣ Create a Job Posting")

    job_title = st.text_input(
        "Job Title", placeholder="e.g. Backend Python Developer"
    )
    job_description = st.text_area(
        "Job Description",
        height=200,
        placeholder=(
            "Paste the full job description here, including "
            "required skills, years of experience, and "
            "responsibilities..."
        )
    )

    st.subheader("2️⃣ Upload Resumes")

    uploaded_files = st.file_uploader(
        "Upload resumes (PDF, DOCX, or TXT)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True
    )

    if st.button("🔍 Score and Rank Resumes", type="primary"):

        if not job_title or not job_description:
            st.error("Please fill in both job title and description.")
        elif not uploaded_files:
            st.error("Please upload at least one resume.")
        else:
            with st.spinner("Parsing resumes and scoring..."):

                resumes = []
                errors = []

                for file in uploaded_files:
                    try:
                        file_bytes = file.read()
                        text = extract_resume_text(
                            file.name, file_bytes
                        )
                        resumes.append({
                            "name": extract_candidate_name(file.name),
                            "filename": file.name,
                            "text": text,
                            "email": extract_email(text),
                            "phone": extract_phone(text),
                        })
                    except Exception as e:
                        errors.append(f"{file.name}: {e}")

                if errors:
                    for err in errors:
                        st.warning(f"⚠️ Skipped — {err}")

                if resumes:
                    ranked = rank_resumes(resumes, job_description)

                    # Save to database
                    job_id = save_job(job_title, job_description)
                    save_candidates(job_id, ranked)

                    st.success(
                        f"✅ Scored {len(ranked)} resume(s)! "
                        "Select this job from the sidebar to view results."
                    )
                    st.balloons()
                else:
                    st.error("No resumes could be parsed.")

# ============================================
# VIEW EXISTING JOB RESULTS
# ============================================
else:
    job_id = int(selected.split("#")[-1].rstrip(")"))
    job = next(j for j in jobs if j["id"] == job_id)

    st.subheader(f"📌 {job['title']}")
    with st.expander("View job description"):
        st.write(job["description"])

    candidates = get_candidates_for_job(job_id)

    if not candidates:
        st.info("No candidates scored for this job yet.")
    else:
        df = pd.DataFrame(candidates)

        # ---------------- TOP METRICS ----------------
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Candidates", len(df))
        with col2:
            st.metric(
                "Strong Matches",
                len(df[df["verdict"] == "Strong Match"])
            )
        with col3:
            st.metric(
                "Avg Score",
                f"{df['final_score'].mean():.1f}"
            )
        with col4:
            st.metric(
                "Top Score",
                f"{df['final_score'].max():.1f}"
            )

        st.markdown("---")

        tab1, tab2 = st.tabs(["🏆 Ranked Shortlist", "📊 Analytics"])

        # ---------------- TAB 1: RANKED LIST ----------------
        with tab1:
            for i, cand in enumerate(candidates, start=1):
                verdict_class = {
                    "Strong Match": "strong-match",
                    "Moderate Match": "moderate-match",
                    "Weak Match": "weak-match"
                }.get(cand["verdict"], "moderate-match")

                with st.expander(
                    f"#{i} — {cand['name']} — "
                    f"{cand['final_score']}/100 ({cand['verdict']})",
                    expanded=(i <= 3)
                ):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        st.markdown(
                            f'<div class="{verdict_class}">'
                            f"<b>{cand['verdict']}</b> — "
                            f"Final Score: {cand['final_score']}/100"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                        st.write("")
                        st.markdown(f"**📧 Email:** {cand['email']}")
                        st.markdown(f"**📞 Phone:** {cand['phone']}")
                        st.markdown(
                            f"**💼 Years Experience:** "
                            f"{cand['years_experience']}"
                        )

                        if cand["matched_skills"]:
                            st.markdown(
                                "**✅ Matched Skills:** " +
                                ", ".join(cand["matched_skills"])
                            )
                        if cand["missing_skills"]:
                            st.markdown(
                                "**❌ Missing Skills:** " +
                                ", ".join(cand["missing_skills"])
                            )

                    with col2:
                        st.metric("TF-IDF Score", f"{cand['tfidf_score']}")
                        st.metric("Keyword Score", f"{cand['keyword_score']}")

            # ---------------- DOWNLOAD CSV ----------------
            st.markdown("---")
            csv_df = df[[
                "name", "email", "phone", "final_score",
                "verdict", "years_experience"
            ]].copy()
            csv = csv_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "⬇️ Download Shortlist as CSV",
                data=csv,
                file_name=f"shortlist_{job['title'].replace(' ', '_')}.csv",
                mime="text/csv"
            )

        # ---------------- TAB 2: ANALYTICS ----------------
        with tab2:
            col1, col2 = st.columns(2)

            with col1:
                fig1 = px.bar(
                    df.sort_values("final_score", ascending=True),
                    x="final_score",
                    y="name",
                    orientation="h",
                    title="Candidate Scores",
                    color="final_score",
                    color_continuous_scale="Greens"
                )
                st.plotly_chart(fig1, use_container_width=True)

            with col2:
                verdict_counts = df["verdict"].value_counts().reset_index()
                verdict_counts.columns = ["verdict", "count"]
                fig2 = px.pie(
                    verdict_counts,
                    names="verdict",
                    values="count",
                    title="Match Distribution"
                )
                st.plotly_chart(fig2, use_container_width=True)

            fig3 = px.scatter(
                df,
                x="years_experience",
                y="final_score",
                size="final_score",
                color="verdict",
                hover_name="name",
                title="Experience vs Score"
            )
            st.plotly_chart(fig3, use_container_width=True)

    if st.button("🗑️ Delete this job"):
        delete_job(job_id)
        st.success("Job deleted.")
        st.rerun()

# Footer
st.markdown("---")
st.caption("📄 Smart Resume Shortlister — TF-IDF ML + keyword matching")