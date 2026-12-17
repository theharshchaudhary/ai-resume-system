from crewai import Agent, Task, Crew, Process
from app.llm import crewai_llm_safe as crewai_llm
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor

# ─── LLM Setup ────────────────────────────────────────────────────────────────
# Same provider as the rest of the app (Ollama or a cloud API), see app/llm.py.

llm = crewai_llm()

# ─── Define Agents ────────────────────────────────────────────────────────────

parser_agent = Agent(
    role="Resume Parser",
    goal="Extract and structure all information from a raw resume PDF into clean JSON format",
    backstory="""You are an expert resume parser with years of experience in 
    extracting structured information from unstructured resume documents. 
    You understand various resume formats used in Nepal and South Asia.""",
    llm=llm,
    verbose=True,
    allow_delegation=False
)

profiler_agent = Agent(
    role="Behavioral Profiler",
    goal="Analyze resume content and compute behavioral trait scores across 5 dimensions",
    backstory="""You are a professional HR analyst specializing in behavioral 
    assessment. You analyze how candidates express their experience through 
    language patterns, action verbs, and project descriptions to infer 
    leadership, problem-solving, communication, adaptability, and technical depth.""",
    llm=llm,
    verbose=True,
    allow_delegation=False
)

critique_agent = Agent(
    role="Resume Critic",
    goal="Compare candidate profile against job description and provide prioritized improvement suggestions",
    backstory="""You are a senior career coach with expertise in resume optimization 
    for the Nepali and South Asian job market. You identify gaps between candidate 
    profiles and job requirements and provide specific, actionable improvement advice.""",
    llm=llm,
    verbose=True,
    allow_delegation=False
)

recommendation_agent = Agent(
    role="Job Recommender",
    goal="Match candidate profile to job listings and rank opportunities by compatibility",
    backstory="""You are a professional job placement specialist familiar with 
    the Nepali job market. You analyze candidate profiles and match them to 
    suitable job opportunities based on skills, experience, and behavioral traits.""",
    llm=llm,
    verbose=True,
    allow_delegation=False
)

# ─── Define Tasks ─────────────────────────────────────────────────────────────

def create_parse_task(resume_text: str) -> Task:
    return Task(
        description=f"""
        Parse the following resume text and extract all relevant information.
        Return a structured summary of the candidate's profile including:
        - Personal information (name, email, phone)
        - Education background
        - Work experience
        - Technical skills
        - Projects
        - Certifications
        
        Resume text:
        {resume_text[:2000]}
        """,
        agent=parser_agent,
        expected_output="A structured summary of the candidate's profile"
    )

def create_profile_task(parsed_summary: str) -> Task:
    return Task(
        description=f"""
        Based on the following candidate profile, analyze their behavioral traits.
        Assess and provide scores and insights for:
        - Leadership potential
        - Problem solving ability  
        - Communication skills
        - Adaptability
        - Technical depth
        
        Candidate profile:
        {parsed_summary}
        """,
        agent=profiler_agent,
        expected_output="Behavioral trait assessment with scores and insights for each dimension"
    )

def create_critique_task(parsed_summary: str, job_description: str) -> Task:
    return Task(
        description=f"""
        Compare this candidate profile against the job description.
        Identify gaps and provide specific improvement suggestions.
        Classify suggestions as High, Medium, or Low priority.
        
        Candidate profile:
        {parsed_summary}
        
        Job description:
        {job_description}
        """,
        agent=critique_agent,
        expected_output="Prioritized list of improvement suggestions classified as High, Medium, and Low priority"
    )

def create_recommendation_task(parsed_summary: str, trait_scores: str) -> Task:
    return Task(
        description=f"""
        Based on this candidate profile and their trait scores, 
        suggest what types of roles and companies would be the best fit.
        Consider the Nepali job market context.
        
        Candidate profile:
        {parsed_summary}
        
        Trait scores:
        {trait_scores}
        """,
        agent=recommendation_agent,
        expected_output="Job role recommendations with reasoning for each suggestion"
    )

# ─── Run Full Pipeline ────────────────────────────────────────────────────────

def run_full_pipeline(resume_text: str, job_description: str = None, trait_scores: dict = None) -> dict:
    print("[CrewAI] Starting full pipeline...")

    # Create tasks
    parse_task = create_parse_task(resume_text)
    profile_task = create_profile_task(resume_text)

    tasks = [parse_task, profile_task]

    agents = [parser_agent, profiler_agent]

    # Add critique if job description provided
    if job_description:
        critique_task = create_critique_task(resume_text, job_description)
        tasks.append(critique_task)
        agents.append(critique_agent)

    # Add recommendation
    scores_str = json.dumps(trait_scores) if trait_scores else "{}"
    recommendation_task = create_recommendation_task(resume_text, scores_str)
    tasks.append(recommendation_task)
    agents.append(recommendation_agent)

    # Create and run crew
    crew = Crew(
        agents=agents,
        tasks=tasks,
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff()

    print("[CrewAI] Pipeline complete!")
    return {
        "crew_output": str(result),
        "tasks_completed": len(tasks)
    }

# ─── Run Critique Only ────────────────────────────────────────────────────────

def run_critique_pipeline(resume_text: str, job_description: str) -> dict:
    print("[CrewAI] Starting critique pipeline...")

    critique_task = create_critique_task(resume_text, job_description)

    crew = Crew(
        agents=[critique_agent],
        tasks=[critique_task],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff()
    return {"crew_output": str(result)}

# ─── Run Recommendation Only ──────────────────────────────────────────────────

def run_recommendation_pipeline(resume_text: str, trait_scores: dict) -> dict:
    print("[CrewAI] Starting recommendation pipeline...")

    scores_str = json.dumps(trait_scores)
    recommendation_task = create_recommendation_task(resume_text, scores_str)

    crew = Crew(
        agents=[recommendation_agent],
        tasks=[recommendation_task],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff()
    return {"crew_output": str(result)}

# ─── Async Wrapper ────────────────────────────────────────────────────────────

executor = ThreadPoolExecutor(max_workers=2)

async def run_full_pipeline_async(resume_text: str, job_description: str = None, trait_scores: dict = None) -> dict:
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        executor,
        lambda: run_full_pipeline(resume_text, job_description, trait_scores)
    )
    return result