"""
title: Outscraper Google Search (Direct API)
author: Ritch
author_url: https://swflproperties.com
description: Search Google for web results using Outscraper API via direct HTTP - returns titles, links, and descriptions
required_open_webui_version: 0.4.0
requirements: requests
version: 2.0.0
licence: MIT
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Union
import json
import requests


class Tools:
    def __init__(self):
        """Initialize the Outscraper Google Search tool."""
        self.citation = False
        self.valves = self.Valves()

    class Valves(BaseModel):
        """Configuration for Outscraper API"""
        OUTSCRAPER_API_KEY: str = Field(
            default="",
            description="Your Outscraper API key from https://app.outscraper.com/profile",
        )
        DEFAULT_PAGES: int = Field(
            default=1, description="Default number of pages to scrape per query (1-10)"
        )
        DEFAULT_LANGUAGE: str = Field(
            default="en",
            description="Default language code for searches (e.g., 'en', 'es', 'fr')",
        )

    async def google_search(
        self,
        query: str,
        pages_per_query: Union[int, str] = 1,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Search Google for web results using Outscraper.

        :param query: Search query (e.g., "Haitian Companies", "python tutorials")
        :param pages_per_query: Number of result pages to fetch (default: 1, max: 10)
        :param language: Language code (optional, uses default from settings if not provided)
        :return: Formatted text with search results including titles, links, and descriptions
        """

        # Validate API key
        if not self.valves.OUTSCRAPER_API_KEY:
            return "❌ ERROR: Outscraper API key not configured. Please add your API key in the tool settings."

        # Use provided language or fall back to default
        search_language = language or self.valves.DEFAULT_LANGUAGE

        # Validate and convert pages_per_query to integer
        try:
            pages_per_query = int(pages_per_query)
        except (ValueError, TypeError):
            pages_per_query = self.valves.DEFAULT_PAGES

        if pages_per_query < 1 or pages_per_query > 10:
            pages_per_query = min(max(pages_per_query, 1), 10)

        try:
            # Emit status update
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Searching Google for: {query}",
                            "done": False,
                        },
                    }
                )

            # Build API URL
            api_url = "https://api.app.outscraper.com/google-search-v3"
            
            # Build parameters
            params = {
                "query": query,
                "pagesPerQuery": pages_per_query,
                "language": search_language,
                "async": "false"
            }
            
            # Headers with API key
            headers = {
                "X-API-KEY": self.valves.OUTSCRAPER_API_KEY
            }

            # Emit status update
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Fetching {pages_per_query} page(s) of results...",
                            "done": False,
                        },
                    }
                )

            # Make API request
            try:
                response = requests.get(api_url, params=params, headers=headers, timeout=30)
                
                # Check response status
                if response.status_code != 200:
                    return f"❌ API Error: Status {response.status_code}\nResponse: {response.text[:500]}"
                
            except requests.exceptions.RequestException as req_err:
                return f"❌ Request Error: {str(req_err)}\n\nPlease check:\n1. Your API key is correct\n2. You have API credits\n3. Try again"

            # Parse response
            try:
                data = response.json()
            except json.JSONDecodeError:
                return f"❌ JSON Parse Error\nResponse: {response.text[:500]}"
            
            # Check for API errors
            if data.get("status") == "Error":
                error_msg = data.get("error", "Unknown error")
                return f"❌ API Error: {error_msg}"

            # Extract results
            results = data.get("data", [])
            
            # Count total results
            total_results = 0
            if results and len(results) > 0:
                organic_results = results[0].get("organic_results", [])
                total_results = len(organic_results)

            # Emit completion status
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Found {total_results} results",
                            "done": True,
                        },
                    }
                )

            # Format results as readable text
            if results and len(results) > 0:
                return self._format_search_results(results[0], query)
            else:
                return f"No results found for query: {query}"

        except Exception as e:
            error_msg = f"❌ ERROR: Failed to search Google: {str(e)}"
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {"description": f"Error: {str(e)}", "done": True},
                    }
                )
            return error_msg

    def _format_search_results(self, data: dict, query: str) -> str:
        """Format Google search results as readable text"""
        output = f"🔍 Google Search Results for: {query}\n"
        output += "=" * 100 + "\n\n"

        # Get organic results
        organic_results = data.get("organic_results", [])

        if not organic_results:
            return f"No results found for query: {query}"

        output += f"📊 Total Results: {len(organic_results)}\n\n"

        for idx, result in enumerate(organic_results, 1):
            output += f"{'─' * 100}\n"
            output += f"#{idx}. {result.get('title', 'N/A')}\n"
            output += f"{'─' * 100}\n"

            # Link
            link = result.get("link", "N/A")
            output += f"🔗 URL: {link}\n"

            # Description/Snippet
            description = result.get("description", result.get("snippet", "N/A"))
            output += f"📝 Description: {description}\n"

            # Display link (if different from link)
            if result.get("displayed_link"):
                output += f"🌐 Display Link: {result.get('displayed_link')}\n"

            # Position in results
            if result.get("position"):
                output += f"📍 Position: {result.get('position')}\n"

            output += "\n"

        # Add search metadata if available
        if data.get("search_metadata"):
            metadata = data["search_metadata"]
            output += f"\n{'═' * 100}\n"
            output += "📊 Search Metadata:\n"
            output += f"{'═' * 100}\n"

            if metadata.get("total_results"):
                output += f"Total Results Available: {metadata.get('total_results')}\n"
            if metadata.get("query"):
                output += f"Query Used: {metadata.get('query')}\n"
            if metadata.get("search_url"):
                output += f"Search URL: {metadata.get('search_url')}\n"

        return output

    async def google_search_news(
        self,
        query: str,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Search Google News for news articles using Outscraper.

        :param query: Search query (e.g., "technology news", "bitcoin news")
        :param language: Language code (optional, uses default from settings if not provided)
        :return: Formatted text with news results
        """

        # Validate API key
        if not self.valves.OUTSCRAPER_API_KEY:
            return "❌ ERROR: Outscraper API key not configured."

        search_language = language or self.valves.DEFAULT_LANGUAGE

        try:
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Searching Google News for: {query}",
                            "done": False,
                        },
                    }
                )

            # Build API URL
            api_url = "https://api.app.outscraper.com/google-search-news"
            
            # Build parameters
            params = {
                "query": query,
                "pagesPerQuery": 1,
                "language": search_language,
                "async": "false"
            }
            
            # Headers with API key
            headers = {
                "X-API-KEY": self.valves.OUTSCRAPER_API_KEY
            }

            # Make API request
            response = requests.get(api_url, params=params, headers=headers, timeout=30)
            
            if response.status_code != 200:
                return f"❌ API Error: Status {response.status_code}\nResponse: {response.text[:500]}"

            data = response.json()
            
            if data.get("status") == "Error":
                return f"❌ API Error: {data.get('error', 'Unknown error')}"

            results = data.get("data", [])

            # Count results
            total_results = 0
            if results and len(results) > 0:
                organic_results = results[0].get("organic_results", [])
                total_results = len(organic_results)

            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Found {total_results} news articles",
                            "done": True,
                        },
                    }
                )

            # Format results
            if results and len(results) > 0:
                return self._format_news_results(results[0], query)
            else:
                return f"No news results found for query: {query}"

        except Exception as e:
            return f"❌ ERROR: Failed to search Google News: {str(e)}"

    def _format_news_results(self, data: dict, query: str) -> str:
        """Format Google News results as readable text"""
        output = f"📰 Google News Results for: {query}\n"
        output += "=" * 100 + "\n\n"

        organic_results = data.get("organic_results", [])

        if not organic_results:
            return f"No news results found for query: {query}"

        output += f"📊 Total Articles: {len(organic_results)}\n\n"

        for idx, result in enumerate(organic_results, 1):
            output += f"{'─' * 100}\n"
            output += f"#{idx}. {result.get('title', 'N/A')}\n"
            output += f"{'─' * 100}\n"

            # Source
            if result.get("source"):
                output += f"📰 Source: {result.get('source')}\n"

            # Link
            link = result.get("link", "N/A")
            output += f"🔗 URL: {link}\n"

            # Description
            description = result.get("description", result.get("snippet", "N/A"))
            output += f"📝 Description: {description}\n"

            # Date
            if result.get("date"):
                output += f"📅 Date: {result.get('date')}\n"

            # Thumbnail
            if result.get("thumbnail"):
                output += f"🖼️ Thumbnail: {result.get('thumbnail')}\n"

            output += "\n"

        return output

    async def batch_google_search(
        self,
        queries: List[str],
        pages_per_query: Union[int, str] = 1,
        language: Optional[str] = None,
        __event_emitter__=None,
    ) -> str:
        """
        Perform multiple Google searches in batch.

        :param queries: List of search queries (e.g., ["python tutorials", "javascript guide"])
        :param pages_per_query: Number of result pages per query (default: 1)
        :param language: Language code (optional, uses default from settings if not provided)
        :return: Formatted text with results for all queries
        """

        if not self.valves.OUTSCRAPER_API_KEY:
            return "❌ ERROR: Outscraper API key not configured."

        search_language = language or self.valves.DEFAULT_LANGUAGE

        # Validate pages_per_query
        try:
            pages_per_query = int(pages_per_query)
        except (ValueError, TypeError):
            pages_per_query = self.valves.DEFAULT_PAGES

        if pages_per_query < 1 or pages_per_query > 10:
            pages_per_query = min(max(pages_per_query, 1), 10)

        output = "🔍 BATCH GOOGLE SEARCH RESULTS\n"
        output += "=" * 100 + "\n\n"

        for i, query in enumerate(queries, 1):
            if __event_emitter__:
                await __event_emitter__(
                    {
                        "type": "status",
                        "data": {
                            "description": f"Processing query {i}/{len(queries)}: {query}",
                            "done": False,
                        },
                    }
                )

            output += f"\n{'█' * 100}\n"
            output += f"QUERY #{i}: {query}\n"
            output += f"{'█' * 100}\n\n"

            result = await self.google_search(
                query=query,
                pages_per_query=pages_per_query,
                language=language,
                __event_emitter__=None  # Suppress individual status updates
            )

            output += result + "\n\n"

        if __event_emitter__:
            await __event_emitter__(
                {
                    "type": "status",
                    "data": {
                        "description": f"Batch search completed: {len(queries)} queries",
                        "done": True,
                    },
                }
            )

        return output
