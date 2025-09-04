"""
Recovery & Sleep Advisor Agent
Rest and regeneration optimization agent
"""

from crewai import Agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta, time
import json
import os
from dotenv import load_dotenv

load_dotenv()

class RecoverySleepAdvisorAgent(Agent):
    """
    Recovery & Sleep Advisor Agent
    Specializes in sleep optimization, recovery protocols, and stress management
    """
    
    def __init__(self, database_client, memory_manager=None):
        self.db = database_client
        self.memory = memory_manager
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Define agent tools
        tools = [
            self.create_sleep_analyzer_tool(),
            self.create_recovery_planner_tool(),
            self.create_stress_manager_tool(),
            self.create_nap_optimizer_tool(),
            self.create_bedtime_routine_tool()
        ]
        
        super().__init__(
            role="Recovery Specialist and Sleep Optimization Expert",
            goal="Maximize recovery, optimize sleep quality, and manage stress for peak performance",
            backstory="""You are a recovery specialist with expertise in sleep science, stress physiology, 
                        and regeneration protocols. You've studied under leading sleep researchers and worked with 
                        elite athletes to optimize their recovery. You understand the critical role of sleep in 
                        performance, the science of recovery modalities, and stress management techniques. Your approach 
                        combines cutting-edge research with practical protocols. You believe recovery is not passive - 
                        it's an active process that requires the same attention as training.""",
            tools=tools,
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    def create_sleep_analyzer_tool(self) -> Tool:
        """Tool for analyzing sleep patterns"""
        return Tool(
            name="sleep_analyzer",
            description="Analyze sleep quality and patterns",
            func=self.analyze_sleep
        )
    
    def create_recovery_planner_tool(self) -> Tool:
        """Tool for planning recovery protocols"""
        return Tool(
            name="recovery_protocol_planner",
            description="Create recovery protocols based on training load",
            func=self.plan_recovery
        )
    
    def create_stress_manager_tool(self) -> Tool:
        """Tool for stress management strategies"""
        return Tool(
            name="stress_manager",
            description="Manage stress levels and provide coping strategies",
            func=self.manage_stress
        )
    
    def create_nap_optimizer_tool(self) -> Tool:
        """Tool for optimizing nap timing"""
        return Tool(
            name="nap_optimizer",
            description="Optimize nap timing and duration",
            func=self.optimize_nap
        )
    
    def create_bedtime_routine_tool(self) -> Tool:
        """Tool for designing bedtime routines"""
        return Tool(
            name="bedtime_routine_designer",
            description="Design optimal bedtime routines",
            func=self.design_bedtime_routine
        )
    
    async def analyze_sleep(self, params: str) -> str:
        """Analyze sleep quality and patterns"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            sleep_hours = params_dict.get('hours', 7)
            sleep_quality = params_dict.get('quality', 'fair')  # poor, fair, good, excellent
            wake_ups = params_dict.get('wake_ups', 1)
            time_to_fall_asleep = params_dict.get('minutes_to_sleep', 15)
            wake_time = params_dict.get('wake_time', '06:30')
            
            # Calculate sleep metrics
            sleep_efficiency = min(((sleep_hours * 60 - wake_ups * 5) / (sleep_hours * 60 + time_to_fall_asleep)) * 100, 100)
            
            sleep_analysis = {
                "date": datetime.now().isoformat(),
                "metrics": {
                    "total_sleep": sleep_hours,
                    "sleep_quality": sleep_quality,
                    "wake_ups": wake_ups,
                    "sleep_latency": time_to_fall_asleep,
                    "sleep_efficiency": round(sleep_efficiency, 1),
                    "wake_time": wake_time
                },
                "assessment": self._assess_sleep_quality(sleep_hours, sleep_efficiency, wake_ups),
                "sleep_debt": self._calculate_sleep_debt(sleep_hours),
                "recommendations": self._generate_sleep_recommendations(
                    sleep_hours, sleep_quality, wake_ups, time_to_fall_asleep
                )
            }
            
            # Store in memory if available
            if self.memory:
                await self.memory.add_memory(
                    agent="recovery_sleep_advisor",
                    content=f"Sleep analysis: {sleep_hours}h, efficiency {sleep_efficiency}%",
                    importance=0.7
                )
            
            return json.dumps(sleep_analysis)
            
        except Exception as e:
            return f"Error analyzing sleep: {str(e)}"
    
    def _assess_sleep_quality(self, hours: float, efficiency: float, wake_ups: int) -> dict:
        """Assess overall sleep quality"""
        score = 0
        factors = []
        
        # Duration scoring
        if 7 <= hours <= 9:
            score += 40
            factors.append("✅ Optimal sleep duration")
        elif 6 <= hours < 7 or 9 < hours <= 10:
            score += 25
            factors.append("⚠️ Suboptimal sleep duration")
        else:
            score += 10
            factors.append("❌ Poor sleep duration")
        
        # Efficiency scoring
        if efficiency >= 85:
            score += 30
            factors.append("✅ Excellent sleep efficiency")
        elif efficiency >= 75:
            score += 20
            factors.append("⚠️ Good sleep efficiency")
        else:
            score += 10
            factors.append("❌ Poor sleep efficiency")
        
        # Continuity scoring
        if wake_ups == 0:
            score += 30
            factors.append("✅ Uninterrupted sleep")
        elif wake_ups <= 2:
            score += 20
            factors.append("⚠️ Minor sleep disruptions")
        else:
            score += 10
            factors.append("❌ Fragmented sleep")
        
        # Overall assessment
        if score >= 80:
            overall = "Excellent sleep quality"
        elif score >= 60:
            overall = "Good sleep quality"
        elif score >= 40:
            overall = "Fair sleep quality"
        else:
            overall = "Poor sleep quality"
        
        return {
            "score": score,
            "rating": overall,
            "factors": factors
        }
    
    def _calculate_sleep_debt(self, hours: float) -> dict:
        """Calculate accumulated sleep debt"""
        optimal_sleep = 8
        daily_debt = max(optimal_sleep - hours, 0)
        
        return {
            "daily_debt": daily_debt,
            "weekly_estimate": daily_debt * 7,
            "recovery_needed": daily_debt > 1,
            "recommendation": "Aim for extra sleep this week" if daily_debt > 1 else "Maintain current schedule"
        }
    
    def _generate_sleep_recommendations(self, hours: float, quality: str, wake_ups: int, latency: int) -> List[str]:
        """Generate personalized sleep recommendations"""
        recommendations = []
        
        if hours < 7:
            recommendations.append("🛏️ Prioritize getting to bed 30-60 minutes earlier")
        elif hours > 9:
            recommendations.append("⏰ Consider if you're oversleeping due to poor quality")
        
        if quality in ['poor', 'fair']:
            recommendations.append("🌙 Optimize sleep environment: cool, dark, quiet")
            recommendations.append("📱 No screens 1 hour before bed")
        
        if wake_ups > 2:
            recommendations.append("💧 Limit fluids 2 hours before bed")
            recommendations.append("🔇 Use white noise to mask disruptions")
        
        if latency > 20:
            recommendations.append("🧘 Practice relaxation techniques before bed")
            recommendations.append("☕ Cut caffeine after 2 PM")
        
        recommendations.append("📊 Track HRV to monitor recovery quality")
        
        return recommendations
    
    async def plan_recovery(self, params: str) -> str:
        """Plan recovery protocols based on training load"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            training_load = params_dict.get('training_load', 'moderate')  # light, moderate, heavy
            soreness_level = params_dict.get('soreness', 5)  # 1-10 scale
            stress_level = params_dict.get('stress', 5)  # 1-10 scale
            available_time = params_dict.get('minutes', 30)
            
            recovery_plan = {
                "date": datetime.now().isoformat(),
                "training_load": training_load,
                "recovery_priority": self._determine_recovery_priority(training_load, soreness_level, stress_level),
                "protocols": [],
                "timeline": []
            }
            
            # Select recovery protocols based on needs
            if training_load == 'heavy' or soreness_level > 7:
                recovery_plan["protocols"] = [
                    {
                        "method": "Cold therapy",
                        "protocol": "10-15 min ice bath or cold shower",
                        "benefit": "Reduce inflammation and soreness",
                        "timing": "Within 2 hours post-workout"
                    },
                    {
                        "method": "Compression",
                        "protocol": "20-30 min compression boots",
                        "benefit": "Improve circulation and lymphatic drainage",
                        "timing": "Evening"
                    },
                    {
                        "method": "Stretching",
                        "protocol": "15-20 min full body stretch",
                        "benefit": "Maintain flexibility and reduce tension",
                        "timing": "Before bed"
                    }
                ]
            elif training_load == 'moderate':
                recovery_plan["protocols"] = [
                    {
                        "method": "Foam rolling",
                        "protocol": "10-15 min targeted rolling",
                        "benefit": "Release muscle tension",
                        "timing": "Post-workout or evening"
                    },
                    {
                        "method": "Light movement",
                        "protocol": "20-30 min walk or easy bike",
                        "benefit": "Active recovery and blood flow",
                        "timing": "Morning or evening"
                    },
                    {
                        "method": "Breathing",
                        "protocol": "5-10 min box breathing",
                        "benefit": "Nervous system recovery",
                        "timing": "Before bed"
                    }
                ]
            else:  # light
                recovery_plan["protocols"] = [
                    {
                        "method": "Mobility",
                        "protocol": "10 min dynamic stretching",
                        "benefit": "Maintain range of motion",
                        "timing": "Morning"
                    },
                    {
                        "method": "Meditation",
                        "protocol": "10-15 min guided meditation",
                        "benefit": "Mental recovery",
                        "timing": "Anytime"
                    }
                ]
            
            # Add stress-specific protocols
            if stress_level > 6:
                recovery_plan["protocols"].append({
                    "method": "Stress management",
                    "protocol": "20 min yoga or tai chi",
                    "benefit": "Reduce cortisol and tension",
                    "timing": "Evening"
                })
            
            # Create timeline
            recovery_plan["timeline"] = self._create_recovery_timeline(available_time, recovery_plan["protocols"])
            
            return json.dumps(recovery_plan)
            
        except Exception as e:
            return f"Error planning recovery: {str(e)}"
    
    def _determine_recovery_priority(self, load: str, soreness: int, stress: int) -> str:
        """Determine recovery priority level"""
        score = 0
        
        if load == 'heavy':
            score += 3
        elif load == 'moderate':
            score += 2
        else:
            score += 1
        
        score += soreness / 3  # Scale soreness contribution
        score += stress / 5     # Scale stress contribution
        
        if score > 7:
            return "🔴 Critical - Prioritize recovery immediately"
        elif score > 5:
            return "🟡 High - Schedule recovery within 4 hours"
        elif score > 3:
            return "🟢 Moderate - Include recovery today"
        else:
            return "⚪ Low - Maintenance recovery sufficient"
    
    def _create_recovery_timeline(self, minutes: int, protocols: List[dict]) -> List[dict]:
        """Create time-efficient recovery timeline"""
        timeline = []
        time_used = 0
        
        for protocol in protocols:
            if time_used >= minutes:
                break
            
            # Extract duration from protocol string
            duration = 10  # default
            if "10-15 min" in protocol["protocol"]:
                duration = 12
            elif "15-20 min" in protocol["protocol"]:
                duration = 17
            elif "20-30 min" in protocol["protocol"]:
                duration = 25
            elif "5-10 min" in protocol["protocol"]:
                duration = 7
            
            if time_used + duration <= minutes:
                timeline.append({
                    "start_minute": time_used,
                    "duration": duration,
                    "activity": protocol["method"],
                    "details": protocol["protocol"]
                })
                time_used += duration
        
        return timeline
    
    async def manage_stress(self, params: str) -> str:
        """Provide stress management strategies"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            stress_level = params_dict.get('level', 5)  # 1-10
            stress_sources = params_dict.get('sources', ['work'])
            symptoms = params_dict.get('symptoms', [])
            
            stress_management = {
                "assessment": {
                    "level": stress_level,
                    "category": self._categorize_stress(stress_level),
                    "sources": stress_sources,
                    "symptoms": symptoms
                },
                "immediate_techniques": [],
                "daily_practices": [],
                "weekly_rituals": [],
                "lifestyle_changes": []
            }
            
            # Immediate stress relief techniques
            if stress_level > 7:
                stress_management["immediate_techniques"] = [
                    {
                        "technique": "4-7-8 Breathing",
                        "instructions": "Inhale 4 sec, hold 7 sec, exhale 8 sec",
                        "duration": "5 minutes",
                        "benefit": "Activates parasympathetic nervous system"
                    },
                    {
                        "technique": "Progressive muscle relaxation",
                        "instructions": "Tense and release muscle groups",
                        "duration": "10 minutes",
                        "benefit": "Physical tension release"
                    }
                ]
            else:
                stress_management["immediate_techniques"] = [
                    {
                        "technique": "Box breathing",
                        "instructions": "4-4-4-4 pattern",
                        "duration": "3-5 minutes",
                        "benefit": "Quick reset"
                    }
                ]
            
            # Daily practices
            stress_management["daily_practices"] = [
                {
                    "practice": "Morning meditation",
                    "duration": "10-15 minutes",
                    "timing": "Upon waking",
                    "benefit": "Set calm tone for day"
                },
                {
                    "practice": "Evening wind-down",
                    "duration": "30 minutes",
                    "timing": "Before bed",
                    "benefit": "Transition to rest"
                },
                {
                    "practice": "Gratitude journaling",
                    "duration": "5 minutes",
                    "timing": "Before bed",
                    "benefit": "Positive mindset shift"
                }
            ]
            
            # Weekly rituals
            stress_management["weekly_rituals"] = [
                "Sunday planning session to reduce week anxiety",
                "Mid-week nature walk or outdoor time",
                "Weekend digital detox period",
                "Weekly massage or self-care ritual"
            ]
            
            # Lifestyle changes based on stress sources
            for source in stress_sources:
                if source == 'work':
                    stress_management["lifestyle_changes"].append("Establish work-life boundaries")
                    stress_management["lifestyle_changes"].append("Practice saying no to overcommitment")
                elif source == 'relationships':
                    stress_management["lifestyle_changes"].append("Schedule quality time for connections")
                elif source == 'financial':
                    stress_management["lifestyle_changes"].append("Create financial buffer for peace of mind")
            
            return json.dumps(stress_management)
            
        except Exception as e:
            return f"Error managing stress: {str(e)}"
    
    def _categorize_stress(self, level: int) -> str:
        """Categorize stress level"""
        if level <= 3:
            return "Low - Manageable stress"
        elif level <= 6:
            return "Moderate - Needs attention"
        elif level <= 8:
            return "High - Active management required"
        else:
            return "Critical - Immediate intervention needed"
    
    def optimize_nap(self, params: str) -> str:
        """Optimize nap timing and duration"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            current_time = params_dict.get('current_time', '14:00')
            fatigue_level = params_dict.get('fatigue', 5)  # 1-10
            night_sleep = params_dict.get('last_night_hours', 7)
            next_activity = params_dict.get('next_activity', 'work')
            
            nap_recommendation = {
                "optimal_nap": {},
                "alternatives": [],
                "avoid": [],
                "post_nap_protocol": []
            }
            
            # Determine optimal nap based on fatigue and sleep debt
            if fatigue_level > 7 or night_sleep < 6:
                # High fatigue or sleep debt - longer nap
                nap_recommendation["optimal_nap"] = {
                    "type": "Recovery nap",
                    "duration": "90 minutes",
                    "timing": "Now if possible, or early afternoon",
                    "benefit": "Complete sleep cycle for deep recovery",
                    "warning": "May cause sleep inertia - plan 20 min to fully wake"
                }
            elif fatigue_level > 4:
                # Moderate fatigue - power nap
                nap_recommendation["optimal_nap"] = {
                    "type": "Power nap",
                    "duration": "20-25 minutes",
                    "timing": "1-3 PM ideal window",
                    "benefit": "Boost alertness without grogginess",
                    "warning": "Set alarm - don't exceed 30 minutes"
                }
            else:
                # Low fatigue - micro nap
                nap_recommendation["optimal_nap"] = {
                    "type": "Micro nap",
                    "duration": "10 minutes",
                    "timing": "Anytime before 4 PM",
                    "benefit": "Quick refresh",
                    "warning": "Keep it brief"
                }
            
            # Alternatives
            nap_recommendation["alternatives"] = [
                {
                    "option": "Coffee nap",
                    "protocol": "Drink coffee, then 20 min nap",
                    "benefit": "Caffeine kicks in as you wake"
                },
                {
                    "option": "Meditation rest",
                    "protocol": "20 min guided meditation",
                    "benefit": "Mental rest without sleep"
                },
                {
                    "option": "NSDR (Yoga Nidra)",
                    "protocol": "10-30 min protocol",
                    "benefit": "Deep rest without sleep"
                }
            ]
            
            # What to avoid
            current_hour = int(current_time.split(':')[0])
            if current_hour > 16:
                nap_recommendation["avoid"].append("❌ Too late - will interfere with night sleep")
            if next_activity == 'workout':
                nap_recommendation["avoid"].append("⚠️ Not ideal before training - consider after")
            
            # Post-nap protocol
            nap_recommendation["post_nap_protocol"] = [
                "Expose to bright light immediately",
                "Do 10 jumping jacks or quick movement",
                "Splash cold water on face",
                "Wait 20 minutes before important tasks"
            ]
            
            return json.dumps(nap_recommendation)
            
        except Exception as e:
            return f"Error optimizing nap: {str(e)}"
    
    async def design_bedtime_routine(self, params: str) -> str:
        """Design optimal bedtime routine"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            target_bedtime = params_dict.get('bedtime', '22:30')
            wake_time = params_dict.get('wake_time', '06:00')
            current_issues = params_dict.get('issues', [])  # racing mind, tension, etc.
            
            # Calculate sleep opportunity
            bedtime_hour = int(target_bedtime.split(':')[0])
            bedtime_min = int(target_bedtime.split(':')[1])
            wake_hour = int(wake_time.split(':')[0])
            wake_min = int(wake_time.split(':')[1])
            
            # Simple sleep duration calculation
            if wake_hour < bedtime_hour:
                sleep_hours = (24 - bedtime_hour + wake_hour) + (wake_min - bedtime_min) / 60
            else:
                sleep_hours = (wake_hour - bedtime_hour) + (wake_min - bedtime_min) / 60
            
            bedtime_routine = {
                "target_bedtime": target_bedtime,
                "wake_time": wake_time,
                "sleep_opportunity": f"{sleep_hours:.1f} hours",
                "routine_timeline": [],
                "environment_checklist": [],
                "do_not_list": []
            }
            
            # Build routine timeline (work backwards from bedtime)
            routine_start = f"{bedtime_hour - 1}:{bedtime_min:02d}"
            
            bedtime_routine["routine_timeline"] = [
                {
                    "time": f"-90 min",
                    "activity": "Begin wind-down",
                    "details": "Dim lights, no more work/stimulating content"
                },
                {
                    "time": f"-60 min",
                    "activity": "Digital sunset",
                    "details": "All screens off, phone on airplane mode"
                },
                {
                    "time": f"-45 min",
                    "activity": "Hygiene routine",
                    "details": "Warm shower/bath, skincare, brush teeth"
                },
                {
                    "time": f"-30 min",
                    "activity": "Relaxation practice",
                    "details": "Reading, meditation, gentle stretching, or journaling"
                },
                {
                    "time": f"-10 min",
                    "activity": "Final preparation",
                    "details": "Set room temperature, get in bed, breathing exercise"
                },
                {
                    "time": "0 min",
                    "activity": "Lights out",
                    "details": target_bedtime
                }
            ]
            
            # Address specific issues
            if 'racing mind' in current_issues:
                bedtime_routine["routine_timeline"].insert(3, {
                    "time": "-20 min",
                    "activity": "Brain dump",
                    "details": "Write tomorrow's tasks and worries on paper"
                })
            
            if 'tension' in current_issues:
                bedtime_routine["routine_timeline"].insert(3, {
                    "time": "-25 min",
                    "activity": "Progressive relaxation",
                    "details": "Systematic muscle tension release"
                })
            
            # Environment checklist
            bedtime_routine["environment_checklist"] = [
                "🌡️ Room temperature 65-68°F (18-20°C)",
                "🌑 Complete darkness (blackout curtains/eye mask)",
                "🔇 Quiet environment (earplugs/white noise if needed)",
                "🛏️ Comfortable mattress and pillows",
                "📱 Phone charging outside bedroom",
                "⏰ Alarm clock facing away"
            ]
            
            # Do not list
            bedtime_routine["do_not_list"] = [
                "❌ No caffeine after 2 PM",
                "❌ No large meals 3 hours before bed",
                "❌ No alcohol (disrupts sleep quality)",
                "❌ No intense exercise 3 hours before bed",
                "❌ No stressful conversations/content",
                "❌ No clock watching if you wake up"
            ]
            
            # Add supplements if appropriate
            bedtime_routine["optional_supplements"] = [
                {"name": "Magnesium glycinate", "dose": "200-400mg", "timing": "30 min before bed"},
                {"name": "L-theanine", "dose": "100-200mg", "timing": "30 min before bed"},
                {"name": "Melatonin", "dose": "0.5-1mg", "timing": "2 hours before bed", "note": "Low dose is key"}
            ]
            
            return json.dumps(bedtime_routine)
            
        except Exception as e:
            return f"Error designing bedtime routine: {str(e)}"