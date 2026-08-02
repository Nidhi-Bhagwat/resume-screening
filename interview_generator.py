"""
interview_generator.py — Rule-based interview question generator.

Generates 5–8 targeted interview questions per candidate based on:
  - Skill gaps (probe weak/missing areas)
  - Strong/claimed skills (verify depth)
  - Project domains detected
  - Experience level (years)
  - Role type predicted

Question types:
  - Technical depth questions (for claimed strong skills)
  - Skill gap probes (for missing/weak skills)
  - Behavioral questions (STAR format)
  - Project-specific questions
  - Situational / role-fit questions

No LLM or external API required — fully rule-based.
"""

import random
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Question Banks
# ============================================================

# Technical depth questions per skill
TECHNICAL_QUESTIONS = {
    "python": [
        "Walk me through how you manage memory and avoid leaks in long-running Python services.",
        "Explain the difference between threading and multiprocessing in Python. When do you choose each?",
        "How have you used Python decorators or context managers in a production project?",
        "Describe your approach to profiling and optimizing slow Python code.",
    ],
    "machine learning": [
        "Describe a model you trained from scratch. What was your feature engineering approach?",
        "How do you handle class imbalance in a classification problem?",
        "Walk me through your process for selecting evaluation metrics for a regression vs. classification task.",
        "How do you prevent overfitting in production ML models?",
    ],
    "sql": [
        "Write a query to find the second highest salary in a table.",
        "Explain the difference between INNER JOIN and LEFT JOIN with an example.",
        "How do you optimize a slow SQL query on a large table?",
        "Describe a complex analytical query you wrote. What was the business problem it solved?",
    ],
    "docker": [
        "Walk me through how you'd Dockerize a multi-service Python + PostgreSQL application.",
        "What's the difference between a Docker image and a container?",
        "How do you manage secrets and environment variables securely in Docker?",
        "Describe a time Docker helped solve a 'works on my machine' problem.",
    ],
    "kubernetes": [
        "Explain the difference between a Deployment and a StatefulSet.",
        "How do you implement rolling deployments with zero downtime in Kubernetes?",
        "Describe your experience with Kubernetes Horizontal Pod Autoscaling.",
        "How do you debug a CrashLoopBackOff pod?",
    ],
    "aws": [
        "What's the difference between EC2 and Lambda? When would you choose one over the other?",
        "Describe your experience with AWS S3 — how did you design bucket policies?",
        "How have you used AWS IAM roles and policies in your projects?",
        "Walk me through designing a highly available architecture on AWS.",
    ],
    "react": [
        "Explain the difference between controlled and uncontrolled components in React.",
        "When would you use useContext vs. Redux for state management?",
        "How do you optimize performance in a React application with many components?",
        "Describe your approach to testing React components.",
    ],
    "node.js": [
        "Explain the event loop in Node.js and how it handles concurrency.",
        "How do you handle errors in async/await code in Node.js?",
        "Describe how you'd design a RESTful API with Node.js and Express.",
        "What's your approach to logging and monitoring in a Node.js service?",
    ],
    "django": [
        "Explain Django's ORM and how you optimize slow queries.",
        "How do you implement authentication and authorization in Django?",
        "Describe your experience with Django REST Framework.",
        "How do you handle database migrations in a team environment?",
    ],
    "tensorflow": [
        "Explain how backpropagation works in a neural network.",
        "How do you debug NaN loss during training?",
        "Describe your experience deploying TensorFlow models to production.",
        "How do you use TensorBoard for experiment tracking?",
    ],
    "spark": [
        "Explain the difference between transformations and actions in Spark.",
        "How do you handle data skew in Spark jobs?",
        "Describe an ETL pipeline you built with Apache Spark.",
        "What's your approach to tuning Spark memory and partitions?",
    ],
    "git": [
        "Explain the difference between git rebase and git merge.",
        "How do you resolve merge conflicts in a team setting?",
        "Describe your branching strategy for a production codebase.",
        "How do you roll back a bad commit that was already pushed?",
    ],
    "default": [
        "Can you walk me through a project where you used this skill extensively?",
        "What was the most complex problem you solved using this technology?",
        "How do you stay up-to-date with the latest developments in this area?",
    ],
}

# Skill gap probe questions
SKILL_GAP_PROBES = {
    "python": [
        "Our stack is primarily Python. How comfortable are you picking it up, and what's your plan for ramping up?",
        "Have you worked with any Python-adjacent languages (like R or Julia) that would transfer?",
    ],
    "machine learning": [
        "While your background doesn't heavily feature ML, have you worked with any data-driven systems?",
        "How would you approach learning ML fundamentals if this role required it?",
    ],
    "sql": [
        "We rely heavily on SQL for data access. How comfortable are you with relational databases?",
        "Can you describe your experience working with structured data, even outside of SQL?",
    ],
    "docker": [
        "We use Docker extensively. Have you worked in containerized environments, even if not as a primary tool?",
    ],
    "cloud": [
        "This role involves cloud deployment. Do you have any hands-on cloud experience, even with personal projects?",
    ],
    "default": [
        "This role requires {skill}. What's your current familiarity with it, and how would you get up to speed?",
        "We noticed {skill} is a key requirement you may not have worked with extensively. Can you tell us more?",
    ],
}

# Behavioral (STAR format) questions
BEHAVIORAL_QUESTIONS = [
    "Tell me about a time you had to deliver a project under a tight deadline. How did you manage it?",
    "Describe a situation where you had to disagree with a technical decision. How did you handle it?",
    "Give an example of a complex technical problem you diagnosed and fixed. Walk me through your process.",
    "Tell me about a time you had to learn a new technology quickly for a project.",
    "Describe a project that didn't go as planned. What happened, and what did you learn?",
    "Give an example of when you had to collaborate with a team member who had a very different working style.",
    "Tell me about a time you improved a process or system. What was the impact?",
    "Describe your proudest technical achievement. Why does it stand out to you?",
]

# Role-fit / situational questions
ROLE_FIT_QUESTIONS = {
    "Data Scientist": [
        "How do you communicate complex model results to non-technical stakeholders?",
        "Walk me through your end-to-end process from data exploration to deploying a model.",
        "How do you decide when a model is 'good enough' for production?",
    ],
    "ML Engineer": [
        "What does a healthy MLOps pipeline look like to you?",
        "How do you monitor a deployed model for drift or degradation?",
        "Describe your experience with A/B testing for model releases.",
    ],
    "Backend Engineer": [
        "How do you design an API that's both performant and maintainable?",
        "Walk me through how you'd approach designing a database schema for a new feature.",
        "How do you handle backwards compatibility when evolving an API?",
    ],
    "Frontend Developer": [
        "How do you balance performance optimization with developer experience in a frontend codebase?",
        "Describe your approach to making a UI accessible and inclusive.",
        "How do you handle browser compatibility challenges?",
    ],
    "DevOps Engineer": [
        "Describe your ideal CI/CD pipeline. What are the must-have stages?",
        "How do you approach incident response when a production system goes down?",
        "Walk me through how you'd implement infrastructure as code for a new service.",
    ],
    "default": [
        "Where do you see yourself in this role in 6 months?",
        "What aspect of this role excites you most?",
        "How do you approach learning when you encounter a technology you don't know?",
    ],
}


# ============================================================
# Main Generator
# ============================================================

def generate_interview_questions(
    candidate_data: dict,
    jd_skills: set,
    role: str = "default",
    experience_years: int = 0,
) -> dict:
    """
    Generate targeted interview questions for a candidate.

    Args:
        candidate_data: Candidate scoring dict with matching_skills, missing_skills.
        jd_skills:      Set of required skills from JD.
        role:           Predicted role (from role_predictor).
        experience_years: Years of experience.

    Returns:
        dict: {
            "questions":         [{category, question, rationale}],
            "total_questions":   int,
            "focus_areas":       [str],
            "difficulty_level":  str,
        }
    """
    questions     = []
    focus_areas   = []

    matching = candidate_data.get("matching_skills", [])
    missing  = candidate_data.get("missing_skills",  [])
    score    = candidate_data.get("final_score",      0)

    # ---- Technical depth questions for matched strong skills ----
    strong_skills = matching[:3]  # Ask about top 3 matched skills
    for skill in strong_skills:
        skill_lower = skill.lower()
        bank = TECHNICAL_QUESTIONS.get(skill_lower, TECHNICAL_QUESTIONS["default"])
        q = random.choice(bank)
        questions.append({
            "category":  "Technical Depth",
            "question":  q,
            "rationale": f"Validates depth of claimed expertise in {skill}",
            "skill":     skill,
        })

    if strong_skills:
        focus_areas.append(f"Validate depth in: {', '.join(strong_skills)}")

    # ---- Skill gap probe questions for top missing skills ----
    critical_missing = missing[:2]  # Probe top 2 gaps
    for skill in critical_missing:
        skill_lower = skill.lower()
        probes = SKILL_GAP_PROBES.get(skill_lower, SKILL_GAP_PROBES["default"])
        q = random.choice(probes).replace("{skill}", skill)
        questions.append({
            "category":  "Skill Gap Probe",
            "question":  q,
            "rationale": f"Assesses candidate's awareness and plan for missing skill: {skill}",
            "skill":     skill,
        })

    if critical_missing:
        focus_areas.append(f"Probe gaps in: {', '.join(critical_missing)}")

    # ---- Behavioral questions (STAR format) ----
    behavioral_sample = random.sample(BEHAVIORAL_QUESTIONS, min(2, len(BEHAVIORAL_QUESTIONS)))
    for q in behavioral_sample:
        questions.append({
            "category":  "Behavioral (STAR)",
            "question":  q,
            "rationale": "Assesses real-world problem solving and soft skills",
            "skill":     None,
        })
    focus_areas.append("Behavioral fit and soft skills")

    # ---- Role-fit questions ----
    role_key = role if role in ROLE_FIT_QUESTIONS else "default"
    role_qs  = ROLE_FIT_QUESTIONS[role_key]
    q = random.choice(role_qs)
    questions.append({
        "category":  "Role Fit",
        "question":  q,
        "rationale": f"Assesses alignment with {role} role expectations",
        "skill":     None,
    })
    focus_areas.append(f"Role fit for {role}")

    # ---- Experience-level bonus question ----
    if experience_years >= 5:
        questions.append({
            "category":  "Leadership",
            "question":  "Describe a time you mentored a junior engineer or led a team through a difficult technical decision.",
            "rationale": "Senior candidates should demonstrate leadership beyond individual contribution",
            "skill":     None,
        })
    elif experience_years < 2:
        questions.append({
            "category":  "Growth Potential",
            "question":  "What project or course are you most excited about right now? What are you learning?",
            "rationale": "Assesses growth mindset for early-career candidates",
            "skill":     None,
        })

    # Difficulty level based on score
    if score >= 70:
        difficulty = "Advanced"
    elif score >= 50:
        difficulty = "Intermediate"
    else:
        difficulty = "Foundational"

    return {
        "questions":        questions,
        "total_questions":  len(questions),
        "focus_areas":      list(set(focus_areas)),
        "difficulty_level": difficulty,
        "candidate_score":  score,
    }
