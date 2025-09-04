"""
Learning/Skills Coach Agent
Knowledge and skill development agent focused on continuous learning
"""

from crewai import Agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv

load_dotenv()

class LearningSkillsCoachAgent(Agent):
    """
    Learning/Skills Coach Agent
    Specializes in learning paths, skill development, and knowledge management
    """
    
    def __init__(self, database_client, memory_manager=None):
        self.db = database_client
        self.memory = memory_manager
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.4,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Define agent tools
        tools = [
            self.create_learning_path_tool(),
            self.create_study_planner_tool(),
            self.create_resource_finder_tool(),
            self.create_progress_tracker_tool(),
            self.create_pomodoro_planner_tool()
        ]
        
        super().__init__(
            role="Learning Architect and Skill Development Coach",
            goal="Design optimal learning paths and accelerate skill acquisition through structured practice",
            backstory="""You are a learning scientist and polymath with expertise in accelerated learning techniques. 
                        You've studied under world-class educators and have mastered the art of skill acquisition. 
                        You understand spaced repetition, deliberate practice, and the neuroscience of learning. 
                        Your specialty is breaking down complex topics into digestible chunks and creating personalized 
                        learning paths. You focus on practical application and believe in 'learning by doing'.""",
            tools=tools,
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    def create_learning_path_tool(self) -> Tool:
        """Tool for creating learning paths"""
        return Tool(
            name="learning_path_creator",
            description="Create structured learning path for a skill or topic",
            func=self.create_learning_path
        )
    
    def create_study_planner_tool(self) -> Tool:
        """Tool for planning study sessions"""
        return Tool(
            name="study_session_planner",
            description="Plan optimal study sessions with Pomodoro timing",
            func=self.plan_study_session
        )
    
    def create_resource_finder_tool(self) -> Tool:
        """Tool for finding learning resources"""
        return Tool(
            name="resource_finder",
            description="Find books, courses, and tutorials for topics",
            func=self.find_resources
        )
    
    def create_progress_tracker_tool(self) -> Tool:
        """Tool for tracking learning progress"""
        return Tool(
            name="progress_tracker",
            description="Track skill progression and knowledge gaps",
            func=self.track_progress
        )
    
    def create_pomodoro_planner_tool(self) -> Tool:
        """Tool for Pomodoro session planning"""
        return Tool(
            name="pomodoro_planner",
            description="Structure Pomodoro learning sessions",
            func=self.plan_pomodoro
        )
    
    async def create_learning_path(self, params: str) -> str:
        """Create structured learning path"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            topic = params_dict.get('topic', 'programming')
            current_level = params_dict.get('level', 'beginner')
            time_available = params_dict.get('hours_per_week', 10)
            goal = params_dict.get('goal', 'proficiency')
            
            learning_path = self._generate_learning_path(topic, current_level, time_available, goal)
            
            # Store in memory if available
            if self.memory:
                await self.memory.add_memory(
                    agent="learning_skills_coach",
                    content=f"Created learning path for {topic}: {json.dumps(learning_path)}",
                    importance=0.8
                )
            
            return json.dumps(learning_path)
            
        except Exception as e:
            return f"Error creating learning path: {str(e)}"
    
    def _generate_learning_path(self, topic: str, level: str, hours: int, goal: str) -> dict:
        """Generate personalized learning path"""
        
        # Calculate timeline based on hours available
        weeks_to_goal = {
            'beginner': {'proficiency': 24, 'competence': 12, 'familiarity': 4},
            'intermediate': {'proficiency': 16, 'competence': 8, 'expertise': 32},
            'advanced': {'expertise': 24, 'mastery': 52}
        }
        
        estimated_weeks = weeks_to_goal.get(level, {}).get(goal, 12)
        
        learning_path = {
            "topic": topic,
            "current_level": level,
            "target_goal": goal,
            "estimated_duration": f"{estimated_weeks} weeks",
            "hours_per_week": hours,
            "total_hours": hours * estimated_weeks,
            "phases": []
        }
        
        # Define learning phases based on topic
        if 'programming' in topic.lower() or 'coding' in topic.lower():
            learning_path["phases"] = [
                {
                    "phase": 1,
                    "name": "Fundamentals",
                    "duration": "2-4 weeks",
                    "focus": ["Syntax basics", "Data structures", "Control flow"],
                    "resources": ["Online tutorials", "Coding exercises", "Documentation"],
                    "milestone": "Complete 50 basic problems"
                },
                {
                    "phase": 2,
                    "name": "Intermediate Concepts",
                    "duration": "4-8 weeks",
                    "focus": ["Algorithms", "Design patterns", "Testing"],
                    "resources": ["Books", "Video courses", "Open source projects"],
                    "milestone": "Build 3 small projects"
                },
                {
                    "phase": 3,
                    "name": "Advanced Application",
                    "duration": "8-12 weeks",
                    "focus": ["System design", "Performance", "Best practices"],
                    "resources": ["Advanced courses", "Conference talks", "Mentorship"],
                    "milestone": "Deploy production application"
                }
            ]
        elif 'language' in topic.lower():
            learning_path["phases"] = [
                {
                    "phase": 1,
                    "name": "Foundation",
                    "duration": "4-6 weeks",
                    "focus": ["Basic vocabulary", "Grammar fundamentals", "Pronunciation"],
                    "resources": ["Language apps", "Textbooks", "Audio lessons"],
                    "milestone": "1000 word vocabulary"
                },
                {
                    "phase": 2,
                    "name": "Conversation",
                    "duration": "6-10 weeks",
                    "focus": ["Speaking practice", "Listening comprehension", "Common phrases"],
                    "resources": ["Conversation partners", "Podcasts", "Movies"],
                    "milestone": "10 minute conversation"
                },
                {
                    "phase": 3,
                    "name": "Fluency",
                    "duration": "10+ weeks",
                    "focus": ["Complex grammar", "Cultural context", "Professional usage"],
                    "resources": ["Native content", "Language exchange", "Immersion"],
                    "milestone": "Professional proficiency"
                }
            ]
        else:
            # Generic learning path
            learning_path["phases"] = [
                {
                    "phase": 1,
                    "name": "Foundation",
                    "duration": f"{estimated_weeks // 4} weeks",
                    "focus": ["Core concepts", "Basic terminology", "Fundamental skills"],
                    "resources": ["Introductory materials", "Online courses", "Books"],
                    "milestone": "Understand basics"
                },
                {
                    "phase": 2,
                    "name": "Application",
                    "duration": f"{estimated_weeks // 2} weeks",
                    "focus": ["Practical application", "Common patterns", "Problem solving"],
                    "resources": ["Projects", "Case studies", "Exercises"],
                    "milestone": "Complete practice projects"
                },
                {
                    "phase": 3,
                    "name": "Mastery",
                    "duration": f"{estimated_weeks // 4} weeks",
                    "focus": ["Advanced techniques", "Optimization", "Innovation"],
                    "resources": ["Research papers", "Expert content", "Original work"],
                    "milestone": "Create original contribution"
                }
            ]
        
        return learning_path
    
    async def plan_study_session(self, params: str) -> str:
        """Plan optimal study session"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            available_time = params_dict.get('minutes', 120)
            topic = params_dict.get('topic', '')
            energy_level = params_dict.get('energy', 'medium')
            
            session_plan = {
                "total_time": available_time,
                "topic": topic,
                "energy_level": energy_level,
                "schedule": []
            }
            
            # Adjust session based on energy level
            if energy_level == 'high':
                # Tackle difficult content when energy is high
                session_plan["schedule"] = [
                    {"time": "0-5 min", "activity": "Review goals and plan", "type": "prep"},
                    {"time": "5-30 min", "activity": "Deep work on hardest concept", "type": "focused"},
                    {"time": "30-35 min", "activity": "Short break", "type": "break"},
                    {"time": "35-60 min", "activity": "Practice problems", "type": "active"},
                    {"time": "60-70 min", "activity": "Break and movement", "type": "break"},
                    {"time": "70-95 min", "activity": "Apply learning to project", "type": "creative"},
                    {"time": "95-100 min", "activity": "Break", "type": "break"},
                    {"time": "100-115 min", "activity": "Review and consolidate", "type": "review"},
                    {"time": "115-120 min", "activity": "Plan next session", "type": "meta"}
                ]
            elif energy_level == 'low':
                # Lighter activities for low energy
                session_plan["schedule"] = [
                    {"time": "0-5 min", "activity": "Gentle warm-up review", "type": "prep"},
                    {"time": "5-20 min", "activity": "Watch educational video", "type": "passive"},
                    {"time": "20-25 min", "activity": "Break", "type": "break"},
                    {"time": "25-40 min", "activity": "Read and highlight", "type": "passive"},
                    {"time": "40-50 min", "activity": "Long break", "type": "break"},
                    {"time": "50-65 min", "activity": "Light practice", "type": "active"},
                    {"time": "65-70 min", "activity": "Break", "type": "break"},
                    {"time": "70-80 min", "activity": "Organize notes", "type": "review"},
                    {"time": "80-90 min", "activity": "Reflection and journaling", "type": "meta"}
                ]
            else:
                # Balanced session for medium energy
                session_plan["schedule"] = [
                    {"time": "0-5 min", "activity": "Set intentions", "type": "prep"},
                    {"time": "5-25 min", "activity": "Learn new concept", "type": "focused"},
                    {"time": "25-30 min", "activity": "Break", "type": "break"},
                    {"time": "30-50 min", "activity": "Practice exercises", "type": "active"},
                    {"time": "50-60 min", "activity": "Break and stretch", "type": "break"},
                    {"time": "60-80 min", "activity": "Apply to project", "type": "creative"},
                    {"time": "80-85 min", "activity": "Break", "type": "break"},
                    {"time": "85-100 min", "activity": "Review and test", "type": "review"},
                    {"time": "100-110 min", "activity": "Document learning", "type": "meta"},
                    {"time": "110-120 min", "activity": "Plan follow-up", "type": "meta"}
                ]
            
            # Trim schedule if less time available
            if available_time < 120:
                scale_factor = available_time / 120
                session_plan["schedule"] = session_plan["schedule"][:int(len(session_plan["schedule"]) * scale_factor)]
            
            return json.dumps(session_plan)
            
        except Exception as e:
            return f"Error planning study session: {str(e)}"
    
    async def find_resources(self, params: str) -> str:
        """Find learning resources for topic"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            topic = params_dict.get('topic', '')
            level = params_dict.get('level', 'beginner')
            format_pref = params_dict.get('format', 'mixed')  # video, text, interactive, mixed
            
            resources = {
                "topic": topic,
                "level": level,
                "recommended_resources": []
            }
            
            # Resource recommendations based on level
            if level == 'beginner':
                resources["recommended_resources"] = [
                    {
                        "type": "course",
                        "name": f"Introduction to {topic}",
                        "platform": "Coursera/edX",
                        "duration": "4-6 weeks",
                        "cost": "Free with certificate option"
                    },
                    {
                        "type": "book",
                        "name": f"{topic} for Beginners",
                        "format": "Physical/eBook",
                        "estimated_reading": "2-3 weeks"
                    },
                    {
                        "type": "tutorial",
                        "name": f"Interactive {topic} Tutorial",
                        "platform": "FreeCodeCamp/Codecademy",
                        "duration": "20-30 hours"
                    },
                    {
                        "type": "video",
                        "name": f"{topic} Crash Course",
                        "platform": "YouTube",
                        "duration": "10-15 hours"
                    }
                ]
            elif level == 'intermediate':
                resources["recommended_resources"] = [
                    {
                        "type": "book",
                        "name": f"Practical {topic}",
                        "format": "Technical book",
                        "estimated_reading": "4-6 weeks"
                    },
                    {
                        "type": "project",
                        "name": f"Build Real {topic} Projects",
                        "platform": "GitHub",
                        "duration": "Ongoing practice"
                    },
                    {
                        "type": "course",
                        "name": f"Advanced {topic} Concepts",
                        "platform": "Udemy/Pluralsight",
                        "duration": "8-10 weeks"
                    }
                ]
            else:  # advanced
                resources["recommended_resources"] = [
                    {
                        "type": "research",
                        "name": f"Latest {topic} Papers",
                        "platform": "arXiv/Google Scholar",
                        "duration": "Ongoing"
                    },
                    {
                        "type": "community",
                        "name": f"{topic} Expert Forums",
                        "platform": "Stack Overflow/Reddit",
                        "duration": "Active participation"
                    },
                    {
                        "type": "contribution",
                        "name": "Open Source Contribution",
                        "platform": "GitHub",
                        "duration": "Project-based"
                    }
                ]
            
            # Add format-specific recommendations
            if format_pref == 'video':
                resources["video_channels"] = [
                    "YouTube Education channels",
                    "Skillshare classes",
                    "MasterClass sessions"
                ]
            elif format_pref == 'text':
                resources["reading_list"] = [
                    "Technical documentation",
                    "Blog posts and articles",
                    "Academic papers"
                ]
            
            return json.dumps(resources)
            
        except Exception as e:
            return f"Error finding resources: {str(e)}"
    
    async def track_progress(self, params: str) -> str:
        """Track learning progress"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            skill = params_dict.get('skill', '')
            hours_practiced = params_dict.get('hours', 0)
            exercises_completed = params_dict.get('exercises', 0)
            projects_done = params_dict.get('projects', 0)
            
            # Calculate progress metrics
            beginner_threshold = 20  # hours
            intermediate_threshold = 100  # hours
            advanced_threshold = 500  # hours
            
            if hours_practiced < beginner_threshold:
                current_level = "Beginner"
                progress_percent = (hours_practiced / beginner_threshold) * 30
            elif hours_practiced < intermediate_threshold:
                current_level = "Intermediate"
                progress_percent = 30 + ((hours_practiced - beginner_threshold) / (intermediate_threshold - beginner_threshold)) * 40
            elif hours_practiced < advanced_threshold:
                current_level = "Advanced"
                progress_percent = 70 + ((hours_practiced - intermediate_threshold) / (advanced_threshold - intermediate_threshold)) * 25
            else:
                current_level = "Expert"
                progress_percent = min(95 + (hours_practiced - advanced_threshold) / 100, 100)
            
            progress_report = {
                "skill": skill,
                "current_level": current_level,
                "progress_percentage": round(progress_percent, 1),
                "total_hours": hours_practiced,
                "exercises_completed": exercises_completed,
                "projects_completed": projects_done,
                "next_milestone": self._get_next_milestone(current_level, hours_practiced),
                "recommendations": self._get_progress_recommendations(current_level, exercises_completed, projects_done)
            }
            
            # Store progress in memory if available
            if self.memory:
                await self.memory.add_memory(
                    agent="learning_skills_coach",
                    content=f"Progress update for {skill}: {current_level} ({progress_percent}%)",
                    importance=0.6
                )
            
            return json.dumps(progress_report)
            
        except Exception as e:
            return f"Error tracking progress: {str(e)}"
    
    def _get_next_milestone(self, level: str, hours: int) -> dict:
        """Get next learning milestone"""
        milestones = {
            "Beginner": {"target": "Complete first project", "hours_needed": max(20 - hours, 5)},
            "Intermediate": {"target": "Build complex application", "hours_needed": max(100 - hours, 20)},
            "Advanced": {"target": "Contribute to open source", "hours_needed": max(200 - hours, 50)},
            "Expert": {"target": "Teach others or publish content", "hours_needed": 100}
        }
        return milestones.get(level, {"target": "Continue practicing", "hours_needed": 10})
    
    def _get_progress_recommendations(self, level: str, exercises: int, projects: int) -> List[str]:
        """Get personalized recommendations based on progress"""
        recommendations = []
        
        if level == "Beginner":
            if exercises < 50:
                recommendations.append("Focus on more practice exercises to build foundation")
            if projects < 1:
                recommendations.append("Start your first project to apply learning")
            recommendations.append("Join a study group or find a learning partner")
        elif level == "Intermediate":
            if projects < 3:
                recommendations.append("Build more projects to solidify understanding")
            recommendations.append("Start reading advanced materials")
            recommendations.append("Begin helping others to reinforce learning")
        else:
            recommendations.append("Focus on real-world applications")
            recommendations.append("Consider teaching or mentoring")
            recommendations.append("Contribute to open source or publish content")
        
        return recommendations
    
    def plan_pomodoro(self, params: str) -> str:
        """Plan Pomodoro learning sessions"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            total_time = params_dict.get('minutes', 120)
            pomodoro_length = params_dict.get('pomodoro_minutes', 25)
            break_length = params_dict.get('break_minutes', 5)
            long_break = params_dict.get('long_break_minutes', 15)
            
            # Calculate number of pomodoros
            cycle_time = pomodoro_length + break_length
            long_cycle_time = pomodoro_length * 4 + break_length * 3 + long_break
            
            pomodoro_plan = {
                "total_time": total_time,
                "pomodoro_length": pomodoro_length,
                "sessions": []
            }
            
            time_used = 0
            session_count = 0
            
            while time_used + pomodoro_length <= total_time:
                session_count += 1
                
                session = {
                    "number": session_count,
                    "type": "pomodoro",
                    "duration": pomodoro_length,
                    "start_time": time_used,
                    "focus": self._get_pomodoro_focus(session_count)
                }
                pomodoro_plan["sessions"].append(session)
                time_used += pomodoro_length
                
                # Add break if there's time
                if session_count % 4 == 0 and time_used + long_break <= total_time:
                    # Long break after 4 pomodoros
                    pomodoro_plan["sessions"].append({
                        "number": session_count,
                        "type": "long_break",
                        "duration": long_break,
                        "start_time": time_used,
                        "activity": "Walk, stretch, hydrate, snack"
                    })
                    time_used += long_break
                elif time_used + break_length <= total_time:
                    # Short break
                    pomodoro_plan["sessions"].append({
                        "number": session_count,
                        "type": "short_break",
                        "duration": break_length,
                        "start_time": time_used,
                        "activity": "Stand, breathe, look away from screen"
                    })
                    time_used += break_length
            
            pomodoro_plan["total_pomodoros"] = session_count
            pomodoro_plan["estimated_productivity"] = f"{session_count * pomodoro_length} minutes of focused work"
            
            return json.dumps(pomodoro_plan)
            
        except Exception as e:
            return f"Error planning Pomodoro: {str(e)}"
    
    def _get_pomodoro_focus(self, session_number: int) -> str:
        """Get focus suggestion for Pomodoro session"""
        focus_rotation = [
            "Learn new concept",
            "Practice exercises",
            "Review and consolidate",
            "Apply to project",
            "Test understanding",
            "Document learning"
        ]
        return focus_rotation[(session_number - 1) % len(focus_rotation)]