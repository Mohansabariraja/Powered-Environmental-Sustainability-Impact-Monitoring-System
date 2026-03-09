#!/usr/bin/env python3
"""
RAG Recommendation Module

Implements Retrieval-Augmented Generation for energy recommendations.
Uses local document store and OpenAI API with deterministic fallback.
"""

import asyncio
import json
import logging
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import hashlib

# Try to import OpenAI, but provide fallback
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI package not available, using template fallback")

@dataclass
class Recommendation:
    """Energy recommendation result."""
    action: str  # The recommended action
    explanation: str  # Why this action helps
    estimated_savings_kwh: float  # Estimated energy savings
    priority: str  # "high", "medium", "low"
    metadata: Dict[str, Any]

class DocumentStore:
    """Local document store for RAG knowledge base."""
    
    def __init__(self, docs_path: str = "docs/knowledge"):
        """
        Initialize document store.
        
        Args:
            docs_path: Path to directory containing knowledge documents
        """
        self.docs_path = Path(docs_path)
        self.docs_path.mkdir(parents=True, exist_ok=True)
        self.documents = {}
        self.index = {}
        
        # Initialize with default documents if none exist
        self._init_default_documents()
        self._build_index()
    
    def _init_default_documents(self):
        """Create default knowledge documents."""
        default_docs = {
            "energy_policies.json": {
                "title": "Campus Energy Policies",
                "content": """
                Campus Energy Efficiency Guidelines:
                
                1. Lighting:
                   - Turn off lights in unoccupied rooms
                   - Use natural light when possible
                   - LED bulbs consume 75% less energy than incandescent
                   - Motion sensors reduce lighting energy by 30-50%
                
                2. HVAC:
                   - Set thermostats to 24°C in summer, 20°C in winter
                   - Close windows when AC is running
                   - Clean filters monthly to maintain efficiency
                   - Use ceiling fans to reduce AC load by 40%
                
                3. Equipment:
                   - Enable power management settings
                   - Unplug devices when not in use (phantom load = 5-10% of bill)
                   - Use power strips for easy shutdown
                   - Consolidate workloads to reduce active devices
                
                4. Behavioral:
                   - Report energy waste to facilities
                   - Use stairs instead of elevators when possible
                   - Share equipment to reduce duplication
                   - Optimize printing (double-sided, draft mode)
                """,
                "category": "policy",
                "last_updated": "2024-01-01"
            },
            
            "best_practices.json": {
                "title": "Energy Best Practices",
                "content": """
                Energy Conservation Best Practices:
                
                Lighting Optimization:
                - Lights on while empty: Immediate 50-100W waste
                - Solution: Motion sensors or manual shutdown
                - Savings: $100-200 per room annually
                
                HVAC Optimization:
                - Overcooling (<20°C when empty): 20-30% extra energy
                - Solution: Raise temperature by 2-3°C in unoccupied spaces
                - Savings: 5-15% of HVAC energy use
                
                Equipment Management:
                - Sustained device operation: Identify unnecessary loads
                - Solution: Schedule shutdowns, use smart plugs
                - Savings: 10-25% of plug load
                
                Peak Demand Reduction:
                - Shift non-essential loads to off-peak hours
                - Use energy storage if available
                - Coordinate with facilities for demand response
                """,
                "category": "best_practice",
                "last_updated": "2024-01-01"
            },
            
            "incident_logs.json": {
                "title": "Historical Incident Logs",
                "content": """
                Past Energy Waste Incidents:
                
                1. R101 Lighting Incident (Jan 15, 2024):
                   - Issue: Lights left on in empty room for 8 hours
                   - Detection: Motion sensor failure
                   - Resolution: Manual shutdown, sensor replacement
                   - Savings: 0.8 kWh prevented, $0.12
                
                2. R205 HVAC Overcooling (Feb 3, 2024):
                   - Issue: AC set to 18°C in unoccupied room
                   - Detection: Temperature sensor anomaly
                   - Resolution: Thermostat adjustment
                   - Savings: 2.5 kWh prevented, $0.38
                
                3. Server Room Sustained Load (Mar 12, 2024):
                   - Issue: Backup server running at 80% capacity unnecessarily
                   - Detection: Power monitoring system
                   - Resolution: Load balancing optimization
                   - Savings: 15 kWh/day, $2.25/day
                
                4. Lab Equipment Phantom Load (Apr 8, 2024):
                   - Issue: Equipment in standby mode consuming power
                   - Detection: Power quality analyzer
                   - Resolution: Smart power strips installation
                   - Savings: 30% reduction in lab energy use
                """,
                "category": "incident",
                "last_updated": "2024-01-01"
            },
            
            "technical_guides.json": {
                "title": "Technical Implementation Guides",
                "content": """
                Implementation Guidelines:
                
                Sensor Deployment:
                - Place occupancy sensors at room entrances
                - Install power meters on major equipment circuits
                - Use temperature sensors near HVAC vents
                - Ensure proper calibration and maintenance
                
                Automation Rules:
                - Lights: Auto-off after 15 minutes of no occupancy
                - HVAC: Adjust setpoint by +2°C when unoccupied
                - Equipment: Schedule nightly shutdowns
                - Monitor: Alert on sustained high consumption
                
                Integration Standards:
                - Use standard MQTT/HTTP protocols
                - Implement proper authentication
                - Ensure data privacy and security
                - Provide API for third-party integration
                
                ROI Calculation:
                - Payback period: Typically 6-18 months
                - Energy savings: 15-35% of total consumption
                - Maintenance reduction: 20-40% through automation
                - Carbon footprint: 10-25% reduction
                """,
                "category": "technical",
                "last_updated": "2024-01-01"
            }
        }
        
        # Write default documents if directory is empty
        if not any(self.docs_path.iterdir()):
            for filename, doc in default_docs.items():
                doc_path = self.docs_path / filename
                with open(doc_path, 'w') as f:
                    json.dump(doc, f, indent=2)
    
    def _build_index(self):
        """Build search index from documents."""
        self.documents = {}
        self.index = {}
        
        for doc_file in self.docs_path.glob("*.json"):
            try:
                with open(doc_file, 'r') as f:
                    doc = json.load(f)
                    
                doc_id = doc_file.stem
                self.documents[doc_id] = doc
                
                # Simple keyword indexing
                content = doc.get("content", "").lower()
                words = re.findall(r'\b\w+\b', content)
                
                for word in set(words):
                    if word not in self.index:
                        self.index[word] = []
                    self.index[word].append(doc_id)
                    
            except Exception as e:
                logging.error(f"Error loading document {doc_file}: {e}")
    
    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Search documents for relevant information.
        
        Args:
            query: Search query
            top_k: Number of documents to return
            
        Returns:
            List of relevant documents
        """
        query_words = re.findall(r'\b\w+\b', query.lower())
        
        # Score documents based on keyword matches
        scores = {}
        for word in query_words:
            if word in self.index:
                for doc_id in self.index[word]:
                    scores[doc_id] = scores.get(doc_id, 0) + 1
        
        # Sort by score and return top documents
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        results = []
        for doc_id, score in sorted_docs[:top_k]:
            doc = self.documents[doc_id]
            results.append({
                "id": doc_id,
                "title": doc.get("title", ""),
                "content": doc.get("content", ""),
                "category": doc.get("category", ""),
                "relevance_score": score
            })
        
        return results

class RAGRecommendationEngine:
    """RAG-based recommendation engine."""
    
    def __init__(self, docs_path: str = "docs/knowledge", openai_api_key: Optional[str] = None):
        """
        Initialize the recommendation engine.
        
        Args:
            docs_path: Path to knowledge documents
            openai_api_key: OpenAI API key (optional)
        """
        self.document_store = DocumentStore(docs_path)
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        
        # Configure OpenAI if available
        if OPENAI_AVAILABLE and self.openai_api_key:
            openai.api_key = self.openai_api_key
            self.llm_available = True
        else:
            self.llm_available = False
            logging.warning("LLM not available, using template fallback")
    
    def generate_recommendation(self, event: Dict[str, Any], forecast: Optional[Dict[str, Any]] = None) -> Recommendation:
        """
        Generate energy recommendation using RAG.
        
        Args:
            event: Sensor event that triggered the recommendation
            forecast: Optional forecast data for context
            
        Returns:
            Recommendation with action and explanation
        """
        # Search for relevant documents
        query = self._build_search_query(event)
        relevant_docs = self.document_store.search(query, top_k=3)
        
        # Generate recommendation
        if self.llm_available:
            return self._generate_llm_recommendation(event, forecast, relevant_docs)
        else:
            return self._generate_template_recommendation(event, forecast, relevant_docs)
    
    def _build_search_query(self, event: Dict[str, Any]) -> str:
        """Build search query from event data."""
        anomaly_type = event.get("anomaly_type", "")
        room_id = event.get("room_id", "")
        device_id = event.get("device_id", "")
        
        query_parts = []
        
        if anomaly_type:
            query_parts.append(anomaly_type.replace("_", " "))
        if room_id:
            query_parts.append("room")
            query_parts.append(room_id)
        if device_id:
            query_parts.append("device")
            query_parts.append(device_id.split("_")[-1])  # Extract device type
            
        # Add general energy terms
        query_parts.extend(["energy", "efficiency", "waste", "savings"])
        
        return " ".join(query_parts)
    
    def _generate_llm_recommendation(self, event: Dict[str, Any], forecast: Optional[Dict[str, Any]], 
                                   relevant_docs: List[Dict[str, Any]]) -> Recommendation:
        """Generate recommendation using LLM."""
        try:
            # Build prompt
            prompt = self._build_rag_prompt(event, forecast, relevant_docs)
            
            # Call LLM
            response = self._call_llm(prompt)
            
            # Parse response
            return self._parse_llm_response(response, event)
            
        except Exception as e:
            logging.error(f"LLM recommendation failed: {e}")
            return self._generate_template_recommendation(event, forecast, relevant_docs)
    
    def _build_rag_prompt(self, event: Dict[str, Any], forecast: Optional[Dict[str, Any]], 
                         relevant_docs: List[Dict[str, Any]]) -> str:
        """Build RAG prompt for LLM."""
        
        # Format context from documents
        context = ""
        for doc in relevant_docs:
            context += f"\nDocument: {doc['title']} ({doc['category']})\n"
            context += f"Content: {doc['content']}\n"
        
        # Format event data
        event_str = json.dumps(event, indent=2)
        
        # Format forecast data
        forecast_str = json.dumps(forecast, indent=2) if forecast else "No forecast available"
        
        prompt = f"""
        You are an energy efficiency expert. Based on the following context and current sensor data, 
        generate a specific, actionable recommendation to reduce energy waste.
        
        Context from knowledge base:
        {context}
        
        Current sensor event:
        {event_str}
        
        Energy forecast (next 10 minutes):
        {forecast_str}
        
        Instructions:
        1. Provide a clear, actionable recommendation (1-2 sentences)
        2. Explain why this action will save energy (1-2 sentences)
        3. Estimate potential energy savings in kWh and cost
        4. Assign priority level (high/medium/low)
        
        Format your response as JSON with these fields:
        {{
            "action": "Specific action to take",
            "explanation": "Why this action helps",
            "estimated_savings_kwh": number,
            "priority": "high|medium|low"
        }}
        
        Be concise, specific, and actionable. Focus on immediate steps that can be taken.
        """
        
        return prompt
    
    def _call_llm(self, prompt: str) -> str:
        """Call LLM with prompt."""
        if not self.llm_available:
            raise Exception("LLM not available")
            
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an energy efficiency expert."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7,
                top_p=1.0
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logging.error(f"OpenAI API call failed: {e}")
            raise
    
    def _parse_llm_response(self, response: str, event: Dict[str, Any]) -> Recommendation:
        """Parse LLM response into Recommendation object."""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                data = json.loads(json_str)
                
                return Recommendation(
                    action=data.get("action", "Take action to reduce energy waste"),
                    explanation=data.get("explanation", "This action will help reduce energy consumption"),
                    estimated_savings_kwh=data.get("estimated_savings_kwh", 0.5),
                    priority=data.get("priority", "medium"),
                    metadata={
                        "source": "llm",
                        "event_type": event.get("anomaly_type", "unknown"),
                        "llm_response": response
                    }
                )
            else:
                # Fallback if no JSON found
                return self._generate_template_recommendation(event, None, [])
                
        except json.JSONDecodeError:
            logging.warning("Failed to parse LLM JSON response")
            return self._generate_template_recommendation(event, None, [])
    
    def _generate_template_recommendation(self, event: Dict[str, Any], forecast: Optional[Dict[str, Any]], 
                                        relevant_docs: List[Dict[str, Any]]) -> Recommendation:
        """Generate recommendation using template fallback."""
        
        anomaly_type = event.get("anomaly_type", "")
        room_id = event.get("room_id", "")
        estimated_waste = event.get("estimated_waste_w", 0)
        
        # Convert estimated waste to kWh (assuming 1 hour duration)
        estimated_savings_kwh = (estimated_waste * 1) / 1000  # kWh
        
        # Template-based recommendations
        if anomaly_type == "lights_on_while_empty":
            action = f"Turn off lights in {room_id}"
            explanation = "Lights consume unnecessary energy when rooms are unoccupied. Motion sensors or manual shutdown can prevent this waste."
            priority = "high"
            
        elif anomaly_type == "ac_overcool_when_empty":
            action = f"Adjust AC temperature in {room_id} to 24°C"
            explanation = "Overcooling unoccupied spaces wastes energy. Raising the temperature by 2-3°C can significantly reduce HVAC load."
            priority = "high"
            
        elif anomaly_type == "sustained_device_on":
            action = f"Check if {event.get('device_id', 'device')} needs to be running"
            explanation = "Devices left on unnecessarily consume power. Consider scheduling shutdowns or using smart power management."
            priority = "medium"
            
        elif anomaly_type == "sudden_power_spike":
            action = f"Investigate power spike in {room_id}"
            explanation = "Sudden power spikes may indicate equipment malfunction or inefficient operation. Check for faulty devices or overloaded circuits."
            priority = "high"
            
        else:
            action = "Review energy usage in this area"
            explanation = "Monitor energy consumption patterns to identify optimization opportunities."
            priority = "low"
        
        # Adjust savings estimate based on anomaly type
        if anomaly_type in ["lights_on_while_empty", "ac_overcool_when_empty"]:
            estimated_savings_kwh *= 1.5  # Higher confidence in savings
        elif anomaly_type == "sudden_power_spike":
            estimated_savings_kwh *= 2.0  # Potential for significant savings
        
        return Recommendation(
            action=action,
            explanation=explanation,
            estimated_savings_kwh=round(estimated_savings_kwh, 3),
            priority=priority,
            metadata={
                "source": "template",
                "event_type": anomaly_type,
                "relevant_docs": [doc["id"] for doc in relevant_docs]
            }
        )

# Utility functions

def create_rag_engine_from_config(config: Dict[str, Any]) -> RAGRecommendationEngine:
    """Create RAG engine from configuration."""
    return RAGRecommendationEngine(
        docs_path=config.get("docs_path", "docs/knowledge"),
        openai_api_key=config.get("openai_api_key")
    )

def format_recommendation_for_dashboard(recommendation: Recommendation) -> Dict[str, Any]:
    """Format recommendation for dashboard display."""
    return {
        "action": recommendation.action,
        "explanation": recommendation.explanation,
        "estimated_savings_kwh": recommendation.estimated_savings_kwh,
        "priority": recommendation.priority,
        "metadata": recommendation.metadata
    }