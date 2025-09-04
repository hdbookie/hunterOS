"""
Career Coach Agent
Provides career guidance, professional development advice, and goal setting support
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

class CareerCoachAgent:
    """AI Career Coach specializing in professional development and career guidance"""
    
    def __init__(self, database_client=None, memory_manager=None):
        self.name = "Career Coach"
        self.role = "Professional Development Advisor"
        self.db_client = database_client
        self._memory = memory_manager
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a career coaching task"""
        try:
            # Extract task information
            task_description = task.get("user_message") or task.get("description") or task.get("task") or str(task)
            
            # Career coaching logic
            response = await self._provide_career_guidance(task_description)
            
            # Store interaction in memory if available
            if self._memory:
                await self._memory.add_memory(
                    agent="career_coach",
                    content=f"Career coaching session - Question: {task_description} | Response: {response}",
                    importance=0.8,
                    metadata={"type": "career_coaching", "user_id": task.get("user_id")}
                )
            
            return {
                "success": True,
                "response": response,
                "agent": "Career Coach",
                "tools_used": ["career_coaching"],
                "agent_actions": [{"agent": "career_coach", "action": "career_guidance", "result": "completed"}]
            }
            
        except Exception as e:
            error_msg = f"I encountered an error while providing career guidance: {str(e)}"
            return {
                "success": False,
                "response": error_msg,
                "agent": "Career Coach",
                "error": str(e)
            }
    
    async def _provide_career_guidance(self, question: str) -> str:
        """Provide career guidance based on the question"""
        question_lower = question.lower()
        
        # Career transition guidance
        if "switch career" in question_lower or "change career" in question_lower:
            if "software" in question_lower or "programming" in question_lower or "coding" in question_lower:
                return self._career_switch_to_tech_advice()
            else:
                return self._general_career_switch_advice()
        
        # Interview preparation
        elif "interview" in question_lower:
            return self._interview_preparation_advice()
        
        # Resume help
        elif "resume" in question_lower or "cv" in question_lower:
            return self._resume_advice()
        
        # Skill development
        elif "skill" in question_lower or "learn" in question_lower:
            return self._skill_development_advice()
        
        # General career advice
        else:
            return self._general_career_advice(question)
    
    def _career_switch_to_tech_advice(self) -> str:
        return """🚀 **Career Switch to Software Development - Action Plan:**

**Phase 1: Foundation Building (Months 1-3)**
• Learn programming fundamentals (Python or JavaScript recommended for beginners)
• Complete online courses (Codecademy, freeCodeCamp, or The Odin Project)
• Build your first simple projects (calculator, todo app, personal website)
• Join developer communities (Reddit r/learnprogramming, Discord servers)

**Phase 2: Skill Development (Months 4-8)**
• Choose a specialization (web development, data science, mobile apps)
• Build 3-5 portfolio projects that showcase your skills
• Learn version control (Git/GitHub)
• Start contributing to open source projects
• Network with developers through meetups and LinkedIn

**Phase 3: Job Search Preparation (Months 6-12)**
• Create a professional portfolio website
• Optimize your LinkedIn profile for tech roles
• Practice coding interviews (LeetCode, HackerRank)
• Consider bootcamps or certifications if needed
• Apply for junior developer positions or internships

**Leverage Your Marketing Background:**
• Technical marketing roles (growth hacker, product marketing)
• Developer relations positions
• Content creation for tech companies
• Project management in tech teams

**Key Resources:**
• Free: freeCodeCamp, The Odin Project, MDN Web Docs
• Paid: Udemy courses, Coursera specializations
• Books: "Clean Code", "You Don't Know JS" series
• Communities: Stack Overflow, GitHub, local meetups"""
    
    def _general_career_switch_advice(self) -> str:
        return """🎯 **Strategic Career Transition Plan:**

**Step 1: Self-Assessment**
• Identify your transferable skills from marketing
• Clarify your values, interests, and career goals
• Research your target industry thoroughly
• Network with professionals in your desired field

**Step 2: Skill Gap Analysis**
• Compare your current skills with job requirements
• Identify the 3-5 most critical skills to develop
• Create a learning plan with specific timelines
• Consider formal education, certifications, or training

**Step 3: Strategic Positioning**
• Update your LinkedIn profile to reflect your transition
• Craft a compelling story about your career change
• Highlight transferable skills in your resume
• Build a portfolio or evidence of your new capabilities

**Step 4: Networking & Opportunities**
• Attend industry events and professional meetups
• Conduct informational interviews
• Consider volunteer work or freelance projects
• Look for bridge roles that combine both skill sets

**Financial Planning:**
• Budget for potential income reduction during transition
• Consider part-time transitions or sabbaticals
• Explore roles in your current company that align with your goals

Would you like me to help you develop a more specific plan based on your target industry?"""
    
    def _interview_preparation_advice(self) -> str:
        return """🎤 **Interview Preparation Checklist:**

**Research Phase:**
• Company mission, values, and recent news
• Role requirements and team structure
• Industry trends and challenges
• Your interviewer's background (LinkedIn)

**Common Questions to Prepare:**
• "Tell me about yourself" (2-minute elevator pitch)
• "Why are you interested in this role/company?"
• "What are your greatest strengths and weaknesses?"
• "Describe a challenging situation and how you handled it"
• "Where do you see yourself in 5 years?"

**STAR Method for Behavioral Questions:**
• **Situation:** Set the context
• **Task:** Explain your responsibility
• **Action:** Describe what you did
• **Result:** Share the outcome

**Questions to Ask Them:**
• "What does success look like in this role?"
• "What are the biggest challenges facing the team?"
• "How would you describe the company culture?"
• "What opportunities are there for professional development?"

**Day-of Tips:**
• Arrive 10-15 minutes early
• Bring copies of your resume
• Dress appropriately for the company culture
• Follow up with a thank-you email within 24 hours

**Practice Makes Perfect:**
• Record yourself answering questions
• Practice with friends or family
• Research the interview format (panel, technical, case study)"""
    
    def _resume_advice(self) -> str:
        return """📄 **Resume Optimization Guide:**

**Structure & Format:**
• Keep it to 1-2 pages maximum
• Use a clean, professional template
• Consistent formatting and font
• Save as PDF to preserve formatting

**Essential Sections:**
• **Header:** Name, phone, email, LinkedIn, location
• **Summary:** 2-3 lines highlighting your value proposition
• **Experience:** Focus on achievements, not just duties
• **Skills:** Technical and relevant soft skills
• **Education:** Include relevant coursework or honors

**Writing Tips:**
• Start bullet points with action verbs (achieved, developed, managed)
• Quantify accomplishments with numbers and metrics
• Tailor content to match job descriptions
• Remove outdated or irrelevant information
• Use keywords from the job posting

**Common Mistakes to Avoid:**
• Generic objectives instead of targeted summaries
• Listing duties instead of accomplishments
• Inconsistent formatting
• Typos and grammatical errors
• Including personal information (age, marital status)

**ATS (Applicant Tracking System) Tips:**
• Use standard section headings
• Include relevant keywords
• Avoid complex formatting or graphics
• Use standard fonts (Arial, Calibri, Times New Roman)

**Example Achievement Bullet Point:**
Instead of: "Responsible for social media marketing"
Try: "Increased social media engagement by 150% and generated 200+ qualified leads through targeted campaigns across LinkedIn and Instagram"

Would you like me to review a specific section of your resume?"""
    
    def _skill_development_advice(self) -> str:
        return """🎓 **Strategic Skill Development Plan:**

**Step 1: Skill Gap Assessment**
• Research job descriptions for your target role
• Identify the top 5 in-demand skills
• Assess your current proficiency level (1-5 scale)
• Prioritize skills with highest ROI for your goals

**Step 2: Learning Strategy**
• **Technical Skills:** Online courses, bootcamps, certifications
• **Soft Skills:** Books, workshops, practice opportunities
• **Industry Knowledge:** Industry publications, webinars, conferences
• **Set SMART goals:** Specific, Measurable, Achievable, Relevant, Time-bound

**Learning Resources:**
• **Free:** Coursera (audit mode), Khan Academy, YouTube, library books
• **Paid:** Udemy, LinkedIn Learning, MasterClass, university courses
• **Hands-on:** Volunteer projects, freelance work, side projects
• **Networking:** Professional associations, meetups, mentorship

**Step 3: Practice & Application**
• Work on real projects to apply new skills
• Seek feedback from experienced professionals
• Document your learning journey (blog, portfolio)
• Teach others what you've learned

**Step 4: Validation & Recognition**
• Pursue relevant certifications
• Add new skills to LinkedIn
• Update your resume with specific examples
• Ask for stretch assignments at work

**Time Management Tips:**
• Dedicate 30-60 minutes daily to learning
• Use commute time for podcasts/audiobooks
• Replace some entertainment time with skill-building
• Join study groups or learning cohorts for accountability

What specific skill are you most interested in developing?"""
    
    def _general_career_advice(self, question: str) -> str:
        return f"""🌟 **Career Guidance & Next Steps:**

Thank you for your career question: "{question}"

**General Career Development Framework:**

**1. Career Clarity:**
• Define your short-term and long-term career goals
• Identify your core values and what motivates you
• Assess your strengths and areas for improvement
• Research career paths that align with your interests

**2. Professional Development:**
• Continuously update your skills and knowledge
• Seek mentorship and build professional relationships
• Take on challenging projects and stretch assignments
• Document your achievements and impact

**3. Strategic Networking:**
• Build authentic relationships in your industry
• Attend professional events and conferences
• Engage with thought leaders on LinkedIn
• Offer value to others before asking for help

**4. Personal Branding:**
• Develop a consistent professional presence online
• Share insights and expertise in your field
• Build a portfolio showcasing your best work
• Craft a compelling personal narrative

**5. Continuous Growth:**
• Stay curious and embrace lifelong learning
• Seek feedback and act on it
• Take calculated risks and step outside your comfort zone
• Maintain work-life balance for long-term success

**Next Steps:**
• Schedule a career planning session to dive deeper
• Identify one specific area to focus on this month
• Connect with a mentor in your field
• Update your LinkedIn profile and resume

Would you like me to provide more specific guidance on any of these areas? I'm here to help you achieve your career goals!"""
    
    async def get_career_assessment(self, user_id: str) -> Dict[str, Any]:
        """Get a personalized career assessment"""
        return {
            "assessment_type": "career_interests_and_skills",
            "recommendations": ["Complete a skills inventory", "Identify career interests", "Research target roles"],
            "next_steps": ["Schedule informational interviews", "Update resume", "Build relevant skills"]
        }
    
    async def create_development_plan(self, user_id: str, career_goal: str) -> Dict[str, Any]:
        """Create a personalized career development plan"""
        return {
            "goal": career_goal,
            "timeline": "6-12 months",
            "milestones": [
                "Complete skill gap analysis",
                "Gain relevant experience/certifications", 
                "Build professional network",
                "Apply for target roles"
            ],
            "resources": ["Online courses", "Professional associations", "Mentorship", "Networking events"]
        }