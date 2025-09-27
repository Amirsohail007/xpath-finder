from browser_use.browser.browser import Browser, BrowserConfig
from browser_use.browser.views import BrowserState
from browser_use.browser.context import BrowserContext

from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from openai import OpenAI

from dotenv import load_dotenv
import asyncio
import json
import traceback
import logging
import base64
import re


logger = logging.getLogger(__name__)
load_dotenv()

llm = ChatOpenAI(model='gpt-4o')


def analyze_image_with_curl(screenshot: base64, search_description: str):
    client = OpenAI()
    
    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Looking at this screenshot, help me identify these elements: {search_description}. Describe their visual appearances and locations."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{screenshot}"
                        }
                    }
                ]
            }
        ],
        max_tokens=500
    )
    return response.choices[0].message.content

def extract_json_from_response(response_text: str):
    try:
        # Try direct parse first
        return json.loads(response_text)
    except json.JSONDecodeError:
        # If that fails, try to find JSON in the text
        try:
            json_str = re.search(r'\{.*\}', response_text, re.DOTALL).group()
            return json.loads(json_str)
        except (AttributeError, json.JSONDecodeError):
            # If all else fails, return empty dict
            return {}

def find_element_with_vision(elements: str, search_fields: dict, screenshot: base64):
    try:
        # Get visual context for all fields
        search_descriptions = ", ".join(search_fields.values())
        vision_description = analyze_image_with_curl(screenshot, search_descriptions)
        # print(f"Vision Analysis: {vision_description}")

        # Prepare the prompt
        llm = ChatOpenAI(temperature=0, model="gpt-4-turbo")
        fields_list = [f"{desc} ({key})" for key, desc in search_fields.items()]
        
        prompt_template = """
        Based on this visual analysis: {vision_analysis}
        
        And these HTML elements:
        {elements}
        
        Map these UI elements to their indices:
        {fields_list}
        
        Return ONLY a valid JSON object with the format: {{"key": index_number}} 
        Example input: Search input (search_button), Sign up button (signup)
        Example output: {{"search_button": 1, "signup": 3}}
        
        Important rules:
        1. Use only the keys provided in parentheses
        2. Only return the JSON object, no other text
        3. Use integer values for indices
        
        JSON output:
        """
        
        prompt = ChatPromptTemplate.from_template(prompt_template)
        messages = prompt.format_messages(
            vision_analysis=vision_description,
            elements=elements,
            fields_list="\n".join(fields_list)
        )

        # Get and parse response
        response = llm.invoke(messages)
        # print(f"Raw Model Response: {response.content}")  # Debug log
        
        # Clean response and parse JSON
        cleaned_response = response.content.strip("` \n")
        parsed = extract_json_from_response(cleaned_response)
        
        # Validate structure
        if not all(isinstance(v, int) for v in parsed.values()):
            raise ValueError("Invalid index values in response")
            
        return parsed
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {}

async def get_selector(search_fields:dict, browser_context:BrowserContext) -> dict:
    selector_dict = {}
    include_attributes=[
                'title', 'type', 'name', 'role', 'tabindex',
                'aria-label', 'placeholder', 'value', 'alt', 'aria-expanded', 'class', 'id',
            ]

    state = await browser_context.get_state()
    element_text = state.element_tree.clickable_elements_to_string(include_attributes=include_attributes)

    result = find_element_with_vision(
        elements=element_text,
        search_fields=search_fields,
        screenshot=state.screenshot,
    )
    print(result)
    for search_key, element_index in result.items():
        selector_dict[search_key] = state.selector_map[element_index].get_advanced_css_selector()
    return selector_dict

async def test():
    browser = Browser(config=BrowserConfig(headless=False, disable_security=True))
    include_attributes=[
                'title', 'type', 'name', 'role', 'tabindex',
                'aria-label', 'placeholder', 'value', 'alt', 'aria-expanded', 
                # 'class', 'id',
            ]

    async with await browser.new_context() as context:
        page = await context.get_current_page()
        await page.goto('https://huggingface.co/')

        selector_needed_for = {
            "search_button": "search input field",
            "signup": "sign up button"
        }
        result = await get_selector(search_fields=selector_needed_for, browser_context=context)
        print(result)
        
        serach_button = page.locator(selector=result['search_button'])
        await serach_button.fill('qwen')
        await serach_button.press(key='Enter')

        selector_searched_element_first_option = {
                "first_element": "from searched result list, select first element"
            }
        result = await get_selector(search_fields=selector_searched_element_first_option, browser_context=context)
        print(result)
        breakpoint()


asyncio.run(test())
