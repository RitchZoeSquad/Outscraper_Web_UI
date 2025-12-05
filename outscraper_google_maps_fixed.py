"""
title: Outscraper Maps Search (Direct API)
author: Ritch
author_url: https://swflproperties.com
description: Search Google Maps using Outscraper API via direct HTTP requests
required_open_webui_version: 0.4.0
requirements: requests
version: 2.0.0
licence: MIT
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Union
import json
import requests
from urllib.parse import quote


class Tools:
    def __init__(self):
        """Initialize the Outscraper Maps tool."""
        self.citation = False
        self.valves = self.Valves()

    class Valves(BaseModel):
        """Configuration for Outscraper API"""
        OUTSCRAPER_API_KEY: str = Field(
            default="",
            description="Your Outscraper API key from https://app.outscraper.com/profile"
        )
        DEFAULT_LANGUAGE: str = Field(
            default="en",
            description="Default language code for searches (e.g., 'en', 'es', 'fr')"
        )

    async def search_google_maps(
        self,
        query: str,
        limit: Union[int, str] = 20,
        language: Optional[str] = None,
        filters: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Search Google Maps for businesses and places using Outscraper API.
        
        :param query: Search query (e.g., "restaurants Manhattan NY", "hotels Miami FL")
        :param limit: Maximum number of results to return (default: 20, max: 500)
        :param language: Language code (optional, uses default from settings if not provided)
        :param filters: Optional JSON filters (e.g., '[{"key":"site","operator":"is blank","value":null}]')
        :return: Formatted text with business information
        """
        
        # Validate API key
        if not self.valves.OUTSCRAPER_API_KEY:
            return "❌ ERROR: Outscraper API key not configured. Please add your API key in the tool settings."

        # Use provided language or fall back to default
        search_language = language or self.valves.DEFAULT_LANGUAGE

        # Validate and convert limit to integer
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 20
        
        if limit < 1 or limit > 500:
            limit = min(max(limit, 1), 500)

        try:
            # Emit status update
            if __event_emitter__:
                await __event_emitter__({
                    "type": "status",
                    "data": {
                        "description": f"Searching Google Maps for: {query}",
                        "done": False
                    }
                })

            # Build API URL
            api_url = "https://api.app.outscraper.com/maps/search-v3"
            
            # Build parameters
            params = {
                "query": query,
                "limit": limit,
                "language": search_language,
                "async": "false"
            }
            
            if filters:
                params["filters"] = filters
            
            # Headers with API key
            headers = {
                "X-API-KEY": self.valves.OUTSCRAPER_API_KEY
            }

            # Emit status update
            if __event_emitter__:
                await __event_emitter__({
                    "type": "status",
                    "data": {
                        "description": "Fetching results from Outscraper...",
                        "done": False
                    }
                })

            # Make API request
            try:
                response = requests.get(api_url, params=params, headers=headers, timeout=30)
                
                # Debug info
                if response.status_code != 200:
                    return f"❌ API Error: Status {response.status_code}\nResponse: {response.text[:500]}"
                
                response.raise_for_status()
                
            except requests.exceptions.RequestException as req_err:
                return f"❌ Request Error: {str(req_err)}\n\nPlease check:\n1. Your API key is correct in tool settings\n2. You have available API credits\n3. Try the query again"
            
            # Parse response
            try:
                data = response.json()
            except json.JSONDecodeError as json_err:
                return f"❌ JSON Parse Error: {str(json_err)}\nResponse text: {response.text[:500]}"
            
            # Check for errors
            if data.get("status") == "Error":
                error_msg = data.get("error", "Unknown error")
                error_details = data.get("error_message", "")
                return f"❌ API Error: {error_msg}\nDetails: {error_details}"
            
            # Extract results
            results = []
            if data.get("data") and len(data["data"]) > 0:
                results = data["data"][0]

            # Emit completion status
            if __event_emitter__:
                await __event_emitter__({
                    "type": "status",
                    "data": {
                        "description": f"Found {len(results)} results",
                        "done": True
                    }
                })

            # Format results as readable text
            if results:
                return self._format_results_as_text(results, query)
            else:
                return f"No results found for query: {query}"

        except Exception as e:
            error_msg = f"❌ ERROR: {str(e)}"
            if __event_emitter__:
                await __event_emitter__({
                    "type": "status",
                    "data": {
                        "description": f"Error: {str(e)}",
                        "done": True
                    }
                })
            return error_msg

    def _format_results_as_text(self, results: List[dict], query: str) -> str:
        """Format results as readable text"""
        output = f"🔍 Search Results for: {query}\n"
        output += f"📊 Total Results: {len(results)}\n"
        output += "=" * 100 + "\n\n"
        
        for idx, place in enumerate(results, 1):
            output += f"{'─' * 100}\n"
            output += f"#{idx}. {place.get('name', 'N/A')}\n"
            output += f"{'─' * 100}\n"
            
            # Basic Info
            output += f"📍 Address: {place.get('full_address', 'N/A')}\n"
            output += f"📞 Phone: {place.get('phone', 'N/A')}\n"
            output += f"🌐 Website: {place.get('site', 'N/A')}\n"
            
            # Rating & Reviews
            rating = place.get('rating', 'N/A')
            reviews = place.get('reviews', 0)
            output += f"⭐ Rating: {rating} ({reviews} reviews)\n"
            
            # Category & Type
            output += f"🏷️ Type: {place.get('type', 'N/A')}\n"
            if place.get('category'):
                output += f"📂 Category: {place.get('category')}\n"
            
            # Description
            if place.get('description'):
                output += f"📝 Description: {place.get('description')}\n"
            
            # Location
            if place.get('city'):
                city_state = f"{place.get('city')}, {place.get('state', '')}"
                output += f"🏙️ Location: {city_state}\n"
            
            # Coordinates
            if place.get('latitude') and place.get('longitude'):
                output += f"📌 Coordinates: {place.get('latitude')}, {place.get('longitude')}\n"
            
            # Working Hours
            if place.get('working_hours_old_format'):
                output += f"🕐 Hours: {place.get('working_hours_old_format')}\n"
            
            # Price Range
            if place.get('range'):
                output += f"💰 Price Range: {place.get('range')}\n"
            
            # Status
            status = place.get('business_status', 'UNKNOWN')
            status_emoji = "✅" if status == "OPERATIONAL" else "⚠️"
            output += f"{status_emoji} Status: {status}\n"
            
            # IDs for reference
            output += f"\n🆔 Place ID: {place.get('place_id', 'N/A')}\n"
            output += f"🆔 Google ID: {place.get('google_id', 'N/A')}\n"
            
            # Reservation/Booking links
            if place.get('booking_appointment_link'):
                output += f"📅 Book: {place.get('booking_appointment_link')}\n"
            
            output += "\n"
        
        return output

    async def search_without_website(
        self,
        query: str,
        limit: Union[int, str] = 20,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Search for businesses WITHOUT websites - great for lead generation!
        
        :param query: Search query (e.g., "restaurants Manhattan NY")
        :param limit: Maximum number of results (default: 20)
        :param language: Language code (optional)
        :return: Formatted text with businesses that don't have websites
        """
        
        # Filter for businesses without websites
        filters = '[{"key":"site","operator":"is blank","value":null}]'
        
        if __event_emitter__:
            await __event_emitter__({
                "type": "status",
                "data": {
                    "description": f"Searching for businesses WITHOUT websites: {query}",
                    "done": False
                }
            })
        
        return await self.search_google_maps(
            query=query,
            limit=limit,
            language=language,
            filters=filters,
            __event_emitter__=__event_emitter
        )

    async def get_place_by_id(
        self,
        place_id: str,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Get details for a specific place by Google Place ID.
        
        :param place_id: Google Place ID (e.g., "ChIJrc9T9fpYwokRdvjYRHT8nI4")
        :param language: Language code (optional)
        :return: Formatted text with place details
        """
        
        if __event_emitter__:
            await __event_emitter__({
                "type": "status",
                "data": {
                    "description": f"Fetching details for place ID: {place_id}",
                    "done": False
                }
            })
        
        return await self.search_google_maps(
            query=place_id,
            limit=1,
            language=language,
            __event_emitter__=__event_emitter
        )

    async def batch_search_maps(
        self,
        queries: List[str],
        limit: Union[int, str] = 20,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Perform multiple Google Maps searches.
        
        :param queries: List of search queries
        :param limit: Results per query (default: 20)
        :param language: Language code (optional)
        :return: Combined formatted results for all queries
        """
        
        if not self.valves.OUTSCRAPER_API_KEY:
            return "❌ ERROR: Outscraper API key not configured."

        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 20

        output = "🔍 BATCH SEARCH RESULTS\n"
        output += "=" * 100 + "\n\n"
        
        for i, query in enumerate(queries, 1):
            if __event_emitter__:
                await __event_emitter__({
                    "type": "status",
                    "data": {
                        "description": f"Processing query {i}/{len(queries)}: {query}",
                        "done": False
                    }
                })
            
            output += f"\n{'█' * 100}\n"
            output += f"QUERY #{i}: {query}\n"
            output += f"{'█' * 100}\n\n"
            
            result = await self.search_google_maps(
                query=query,
                limit=limit,
                language=language,
                __event_emitter__=None  # Suppress individual status updates
            )
            
            output += result + "\n\n"
        
        if __event_emitter__:
            await __event_emitter__({
                "type": "status",
                "data": {
                    "description": f"Batch search completed: {len(queries)} queries processed",
                    "done": True
                }
            })
        
        return output
