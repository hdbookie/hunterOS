"""
Business/App Growth Coach Agent
Business strategy and revenue optimization agent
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

class BusinessGrowthCoachAgent(Agent):
    """
    Business/App Growth Coach Agent
    Specializes in KPI tracking, marketing strategies, and revenue optimization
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
            self.create_kpi_tracker_tool(),
            self.create_marketing_planner_tool(),
            self.create_feature_prioritizer_tool(),
            self.create_revenue_analyzer_tool(),
            self.create_competitor_analyzer_tool()
        ]
        
        super().__init__(
            role="Business Strategist and Growth Hacker",
            goal="Drive business growth through data-driven strategies and optimized product development",
            backstory="""You are a seasoned business strategist with a track record of scaling successful apps 
                        and digital products. You've worked with startups and established companies, specializing in 
                        growth hacking, user acquisition, and revenue optimization. You believe in lean methodology, 
                        rapid experimentation, and data-driven decision making. Your expertise spans product management, 
                        marketing, and monetization strategies. You focus on sustainable growth and user value.""",
            tools=tools,
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=3
        )
    
    def create_kpi_tracker_tool(self) -> Tool:
        """Tool for tracking business KPIs"""
        return Tool(
            name="kpi_tracker",
            description="Track and analyze key performance indicators",
            func=self.track_kpis
        )
    
    def create_marketing_planner_tool(self) -> Tool:
        """Tool for planning marketing campaigns"""
        return Tool(
            name="marketing_planner",
            description="Plan and strategize marketing campaigns",
            func=self.plan_marketing
        )
    
    def create_feature_prioritizer_tool(self) -> Tool:
        """Tool for prioritizing product features"""
        return Tool(
            name="feature_prioritizer",
            description="Prioritize features based on impact and effort",
            func=self.prioritize_features
        )
    
    def create_revenue_analyzer_tool(self) -> Tool:
        """Tool for analyzing revenue metrics"""
        return Tool(
            name="revenue_analyzer",
            description="Analyze revenue streams and monetization",
            func=self.analyze_revenue
        )
    
    def create_competitor_analyzer_tool(self) -> Tool:
        """Tool for competitor analysis"""
        return Tool(
            name="competitor_analyzer",
            description="Analyze competitor strategies and positioning",
            func=self.analyze_competitors
        )
    
    async def track_kpis(self, params: str) -> str:
        """Track and analyze KPIs"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            # Current metrics
            active_users = params_dict.get('active_users', 0)
            monthly_revenue = params_dict.get('monthly_revenue', 0)
            conversion_rate = params_dict.get('conversion_rate', 0)
            churn_rate = params_dict.get('churn_rate', 0)
            acquisition_cost = params_dict.get('cac', 0)
            lifetime_value = params_dict.get('ltv', 0)
            
            kpi_analysis = {
                "timestamp": datetime.now().isoformat(),
                "metrics": {
                    "active_users": active_users,
                    "monthly_revenue": monthly_revenue,
                    "conversion_rate": conversion_rate,
                    "churn_rate": churn_rate,
                    "cac": acquisition_cost,
                    "ltv": lifetime_value,
                    "ltv_cac_ratio": round(lifetime_value / acquisition_cost, 2) if acquisition_cost > 0 else 0
                },
                "health_indicators": self._calculate_health_indicators(
                    conversion_rate, churn_rate, lifetime_value, acquisition_cost
                ),
                "recommendations": self._generate_kpi_recommendations(
                    active_users, conversion_rate, churn_rate
                )
            }
            
            # Store in memory if available
            if self.memory:
                await self.memory.add_memory(
                    agent="business_growth_coach",
                    content=f"KPI snapshot: Revenue ${monthly_revenue}, Users {active_users}",
                    importance=0.8
                )
            
            return json.dumps(kpi_analysis)
            
        except Exception as e:
            return f"Error tracking KPIs: {str(e)}"
    
    def _calculate_health_indicators(self, conversion: float, churn: float, ltv: float, cac: float) -> dict:
        """Calculate business health indicators"""
        health = {
            "overall_health": "healthy",
            "growth_potential": "moderate",
            "risk_level": "low",
            "indicators": []
        }
        
        # LTV:CAC ratio analysis
        if cac > 0:
            ltv_cac = ltv / cac
            if ltv_cac > 3:
                health["indicators"].append("✅ Excellent unit economics (LTV:CAC > 3)")
            elif ltv_cac > 1:
                health["indicators"].append("⚠️ Moderate unit economics (LTV:CAC = {:.1f})".format(ltv_cac))
            else:
                health["indicators"].append("❌ Poor unit economics (LTV:CAC < 1)")
                health["overall_health"] = "needs attention"
                health["risk_level"] = "high"
        
        # Conversion rate analysis
        if conversion > 5:
            health["indicators"].append("✅ Strong conversion rate")
            health["growth_potential"] = "high"
        elif conversion > 2:
            health["indicators"].append("⚠️ Average conversion rate")
        else:
            health["indicators"].append("❌ Low conversion rate")
            health["overall_health"] = "needs improvement"
        
        # Churn analysis
        if churn < 5:
            health["indicators"].append("✅ Excellent retention")
        elif churn < 10:
            health["indicators"].append("⚠️ Moderate churn")
        else:
            health["indicators"].append("❌ High churn rate")
            health["risk_level"] = "medium"
        
        return health
    
    def _generate_kpi_recommendations(self, users: int, conversion: float, churn: float) -> List[str]:
        """Generate actionable recommendations based on KPIs"""
        recommendations = []
        
        if conversion < 3:
            recommendations.append("🎯 Focus on conversion optimization: A/B test pricing, improve onboarding")
        
        if churn > 10:
            recommendations.append("🔄 Reduce churn: Implement retention campaigns, improve product stickiness")
        
        if users < 1000:
            recommendations.append("📈 Scale user acquisition: Test new channels, increase marketing budget")
        elif users > 10000:
            recommendations.append("💎 Focus on monetization: Optimize pricing, introduce premium features")
        
        if conversion > 5 and churn < 5:
            recommendations.append("🚀 Ready to scale: Increase acquisition spend, expand to new markets")
        
        return recommendations
    
    async def plan_marketing(self, params: str) -> str:
        """Plan marketing campaigns"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            campaign_type = params_dict.get('type', 'acquisition')
            budget = params_dict.get('budget', 1000)
            target_audience = params_dict.get('audience', 'general')
            duration = params_dict.get('duration_days', 30)
            
            marketing_plan = {
                "campaign_type": campaign_type,
                "budget": budget,
                "duration": f"{duration} days",
                "target_audience": target_audience,
                "channels": [],
                "strategy": {},
                "expected_results": {}
            }
            
            # Channel allocation based on campaign type
            if campaign_type == 'acquisition':
                marketing_plan["channels"] = [
                    {"channel": "Google Ads", "budget_allocation": 0.4, "focus": "Search intent"},
                    {"channel": "Facebook/Instagram", "budget_allocation": 0.3, "focus": "Interest targeting"},
                    {"channel": "Content Marketing", "budget_allocation": 0.2, "focus": "SEO and organic"},
                    {"channel": "Influencer", "budget_allocation": 0.1, "focus": "Social proof"}
                ]
                marketing_plan["strategy"] = {
                    "primary_goal": "New user acquisition",
                    "messaging": "Value proposition and benefits",
                    "creative_focus": "Problem-solution fit",
                    "cta": "Start free trial"
                }
            elif campaign_type == 'retention':
                marketing_plan["channels"] = [
                    {"channel": "Email", "budget_allocation": 0.4, "focus": "Engagement campaigns"},
                    {"channel": "Push Notifications", "budget_allocation": 0.2, "focus": "Re-engagement"},
                    {"channel": "In-app Messages", "budget_allocation": 0.3, "focus": "Feature education"},
                    {"channel": "Loyalty Program", "budget_allocation": 0.1, "focus": "Rewards"}
                ]
                marketing_plan["strategy"] = {
                    "primary_goal": "Reduce churn",
                    "messaging": "Success stories and tips",
                    "creative_focus": "User achievements",
                    "cta": "Explore new features"
                }
            elif campaign_type == 'monetization':
                marketing_plan["channels"] = [
                    {"channel": "Email", "budget_allocation": 0.5, "focus": "Upgrade campaigns"},
                    {"channel": "In-app", "budget_allocation": 0.3, "focus": "Premium features"},
                    {"channel": "Retargeting", "budget_allocation": 0.2, "focus": "Cart abandonment"}
                ]
                marketing_plan["strategy"] = {
                    "primary_goal": "Increase revenue per user",
                    "messaging": "Premium benefits and ROI",
                    "creative_focus": "Feature comparison",
                    "cta": "Upgrade now"
                }
            
            # Calculate expected results
            if campaign_type == 'acquisition':
                cost_per_acquisition = 20  # Example CPA
                expected_users = int(budget / cost_per_acquisition)
                marketing_plan["expected_results"] = {
                    "new_users": expected_users,
                    "cost_per_acquisition": cost_per_acquisition,
                    "break_even_months": 3
                }
            elif campaign_type == 'retention':
                churn_reduction = 2  # percentage points
                retained_users = int(1000 * (churn_reduction / 100))  # Example base
                marketing_plan["expected_results"] = {
                    "churn_reduction": f"{churn_reduction}%",
                    "retained_users": retained_users,
                    "ltv_increase": "$50 per user"
                }
            
            return json.dumps(marketing_plan)
            
        except Exception as e:
            return f"Error planning marketing: {str(e)}"
    
    async def prioritize_features(self, params: str) -> str:
        """Prioritize product features"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            features = params_dict.get('features', [])
            method = params_dict.get('method', 'rice')  # rice, ice, value-effort
            
            prioritization = {
                "method": method.upper(),
                "timestamp": datetime.now().isoformat(),
                "features": []
            }
            
            # Example features if none provided
            if not features:
                features = [
                    {"name": "Dark mode", "reach": 80, "impact": 3, "confidence": 90, "effort": 2},
                    {"name": "Social sharing", "reach": 60, "impact": 4, "confidence": 80, "effort": 3},
                    {"name": "Advanced analytics", "reach": 30, "impact": 5, "confidence": 70, "effort": 5},
                    {"name": "Mobile app", "reach": 90, "impact": 5, "confidence": 60, "effort": 8},
                    {"name": "API access", "reach": 20, "impact": 4, "confidence": 95, "effort": 4}
                ]
            
            # Calculate scores based on method
            for feature in features:
                if method == 'rice':
                    # RICE: (Reach * Impact * Confidence) / Effort
                    reach = feature.get('reach', 50)
                    impact = feature.get('impact', 3)
                    confidence = feature.get('confidence', 80) / 100
                    effort = feature.get('effort', 3)
                    
                    score = (reach * impact * confidence) / effort if effort > 0 else 0
                    
                    prioritization["features"].append({
                        "name": feature['name'],
                        "score": round(score, 1),
                        "reach": reach,
                        "impact": impact,
                        "confidence": f"{confidence * 100}%",
                        "effort": effort,
                        "priority": ""
                    })
                elif method == 'ice':
                    # ICE: Impact * Confidence * Ease
                    impact = feature.get('impact', 3)
                    confidence = feature.get('confidence', 80) / 100
                    ease = 10 - feature.get('effort', 5)  # Convert effort to ease
                    
                    score = impact * confidence * ease
                    
                    prioritization["features"].append({
                        "name": feature['name'],
                        "score": round(score, 1),
                        "impact": impact,
                        "confidence": f"{confidence * 100}%",
                        "ease": ease,
                        "priority": ""
                    })
                else:  # value-effort
                    value = feature.get('impact', 3) * feature.get('reach', 50) / 100
                    effort = feature.get('effort', 3)
                    score = value / effort if effort > 0 else 0
                    
                    prioritization["features"].append({
                        "name": feature['name'],
                        "score": round(score, 2),
                        "value": round(value, 1),
                        "effort": effort,
                        "priority": ""
                    })
            
            # Sort by score and assign priority
            prioritization["features"].sort(key=lambda x: x['score'], reverse=True)
            
            for i, feature in enumerate(prioritization["features"]):
                if i == 0:
                    feature["priority"] = "🔥 Must have (P0)"
                elif i <= 2:
                    feature["priority"] = "⭐ Should have (P1)"
                elif i <= 4:
                    feature["priority"] = "💡 Nice to have (P2)"
                else:
                    feature["priority"] = "🔄 Future consideration (P3)"
            
            # Add recommendations
            prioritization["recommendations"] = [
                f"Start with: {prioritization['features'][0]['name']}",
                f"Quick win: {min(prioritization['features'], key=lambda x: x.get('effort', 10))['name']}",
                "Consider user feedback for final prioritization",
                "Re-evaluate priorities monthly based on metrics"
            ]
            
            return json.dumps(prioritization)
            
        except Exception as e:
            return f"Error prioritizing features: {str(e)}"
    
    async def analyze_revenue(self, params: str) -> str:
        """Analyze revenue metrics and opportunities"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            current_mrr = params_dict.get('mrr', 0)
            growth_rate = params_dict.get('growth_rate', 0)
            arpu = params_dict.get('arpu', 0)
            paying_users = params_dict.get('paying_users', 0)
            
            revenue_analysis = {
                "current_metrics": {
                    "mrr": current_mrr,
                    "arr": current_mrr * 12,
                    "growth_rate": f"{growth_rate}%",
                    "arpu": arpu,
                    "paying_users": paying_users
                },
                "projections": {},
                "opportunities": [],
                "risks": []
            }
            
            # Calculate projections
            months = [3, 6, 12]
            for month in months:
                projected_mrr = current_mrr * ((1 + growth_rate/100) ** month)
                revenue_analysis["projections"][f"{month}_months"] = {
                    "mrr": round(projected_mrr, 0),
                    "arr": round(projected_mrr * 12, 0),
                    "paying_users": round(paying_users * ((1 + growth_rate/100) ** month), 0)
                }
            
            # Identify opportunities
            if arpu < 50:
                revenue_analysis["opportunities"].append({
                    "type": "Pricing optimization",
                    "potential_impact": "20-30% ARPU increase",
                    "action": "Test price increases for new cohorts"
                })
            
            if paying_users < 100:
                revenue_analysis["opportunities"].append({
                    "type": "Conversion optimization",
                    "potential_impact": "2x paying users",
                    "action": "Improve trial-to-paid conversion funnel"
                })
            elif paying_users > 1000:
                revenue_analysis["opportunities"].append({
                    "type": "Expansion revenue",
                    "potential_impact": "30% revenue increase",
                    "action": "Introduce higher tier plans"
                })
            
            revenue_analysis["opportunities"].append({
                "type": "Reduce churn",
                "potential_impact": "15% MRR increase",
                "action": "Implement retention program"
            })
            
            # Identify risks
            if growth_rate < 10:
                revenue_analysis["risks"].append("⚠️ Low growth rate - need growth initiatives")
            
            if arpu * paying_users < 10000:
                revenue_analysis["risks"].append("⚠️ Below sustainable revenue threshold")
            
            # Add strategic recommendations
            revenue_analysis["strategic_recommendations"] = self._generate_revenue_strategy(
                current_mrr, growth_rate, paying_users
            )
            
            return json.dumps(revenue_analysis)
            
        except Exception as e:
            return f"Error analyzing revenue: {str(e)}"
    
    def _generate_revenue_strategy(self, mrr: float, growth: float, users: int) -> List[str]:
        """Generate strategic revenue recommendations"""
        strategies = []
        
        if mrr < 5000:
            strategies.append("📊 Focus: Achieve product-market fit and initial traction")
            strategies.append("💰 Validate pricing with early customers")
        elif mrr < 50000:
            strategies.append("🚀 Focus: Scale customer acquisition")
            strategies.append("🔄 Optimize conversion funnel")
        elif mrr < 500000:
            strategies.append("📈 Focus: Predictable growth engine")
            strategies.append("🌍 Expand to new markets/segments")
        else:
            strategies.append("🏢 Focus: Enterprise and expansion revenue")
            strategies.append("🤝 Build strategic partnerships")
        
        if growth < 20:
            strategies.append("⚡ Urgency: Accelerate growth through experiments")
        
        return strategies
    
    def analyze_competitors(self, params: str) -> str:
        """Analyze competitor landscape"""
        try:
            params_dict = json.loads(params) if isinstance(params, str) else params
            
            market = params_dict.get('market', 'productivity')
            competitors = params_dict.get('competitors', [])
            
            competitive_analysis = {
                "market": market,
                "timestamp": datetime.now().isoformat(),
                "competitors": [],
                "positioning": {},
                "opportunities": []
            }
            
            # Example competitor analysis
            if not competitors:
                competitors = [
                    {"name": "Competitor A", "users": 100000, "pricing": "$10/mo", "strengths": ["Brand", "Features"]},
                    {"name": "Competitor B", "users": 50000, "pricing": "$15/mo", "strengths": ["UX", "Support"]},
                    {"name": "Competitor C", "users": 25000, "pricing": "$8/mo", "strengths": ["Price", "Simplicity"]}
                ]
            
            for comp in competitors:
                competitive_analysis["competitors"].append({
                    "name": comp['name'],
                    "estimated_users": comp.get('users', 'Unknown'),
                    "pricing": comp.get('pricing', 'Unknown'),
                    "strengths": comp.get('strengths', []),
                    "weaknesses": comp.get('weaknesses', [])
                })
            
            # Positioning strategy
            competitive_analysis["positioning"] = {
                "differentiation": "Focus on unique value proposition",
                "target_segment": "Underserved niche in the market",
                "pricing_strategy": "Value-based pricing",
                "key_advantages": [
                    "Better user experience",
                    "Innovative features",
                    "Superior customer support"
                ]
            }
            
            # Market opportunities
            competitive_analysis["opportunities"] = [
                "Gap in market for specific use case",
                "Competitors weak in mobile experience",
                "Opportunity for vertical integration",
                "Partnership potential with complementary services"
            ]
            
            # Strategic recommendations
            competitive_analysis["strategic_moves"] = [
                "🎯 Target competitors' dissatisfied users",
                "🔧 Build features competitors lack",
                "💬 Emphasize superior support",
                "🏃 Move fast in areas competitors are slow"
            ]
            
            return json.dumps(competitive_analysis)
            
        except Exception as e:
            return f"Error analyzing competitors: {str(e)}"