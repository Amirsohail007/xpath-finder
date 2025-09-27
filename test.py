import asyncio
import json

import pytest

from browser_use.browser.browser import Browser, BrowserConfig
from browser_use.dom.views import ElementTreeSerializer
from browser_use.utils import time_execution_sync
from browser_use import ActionResult, Agent, Controller

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from browser_use import Agent
from pydantic import BaseModel
from typing import List


load_dotenv()
llm = ChatOpenAI(model='gpt-4o')


class Xpath(BaseModel):
    action_name: str
    absolute_xpath_post_title: str


class Xpaths(BaseModel):
    xpaths: List[Xpath]



from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import os
import platform
import re
import textwrap
import uuid
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

from dotenv import load_dotenv
from google.api_core.exceptions import ResourceExhausted
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
	AIMessage,
	BaseMessage,
	HumanMessage,
	SystemMessage,
)
from lmnr import observe
from openai import RateLimitError
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, ValidationError

from browser_use.agent.message_manager.service import MessageManager
from browser_use.agent.prompts import AgentMessagePrompt, PlannerPrompt, SystemPrompt
from browser_use.agent.views import (
	ActionResult,
	AgentError,
	AgentHistory,
	AgentHistoryList,
	AgentOutput,
	AgentStepInfo,
)
from browser_use.browser.browser import Browser
from browser_use.browser.context import BrowserContext
from browser_use.browser.views import BrowserState, BrowserStateHistory
from browser_use.controller.registry.views import ActionModel
from browser_use.controller.service import Controller
from browser_use.dom.history_tree_processor.service import (
	DOMHistoryElement,
	HistoryTreeProcessor,
)
from browser_use.telemetry.service import ProductTelemetry
from browser_use.telemetry.views import (
	AgentEndTelemetryEvent,
	AgentRunTelemetryEvent,
	AgentStepTelemetryEvent,
)
from browser_use.utils import time_execution_async

load_dotenv()
logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)



# controller = Controller(output_model=Xpaths)
controller = Controller()
message_manager = MessageManager(
    llm=llm,
    task=task,
    action_descriptions=controller.registry.get_prompt_description(),
    system_prompt_class=SystemPrompt,
    max_input_tokens=128000,
    include_attributes=[
			'title',
			'type',
			'name',
			'role',
			'tabindex',
			'aria-label',
			'placeholder',
			'value',
			'alt',
			'aria-expanded',
		],
    max_error_length=400,
    max_actions_per_step=10,
    message_context=None,
    sensitive_data=None,
)

history = AgentHistoryList(history=[])
use_vision = True
step_info = None
tool_calling_method = 'auto'
action_descriptions = controller.registry.get_prompt_description()

message_manager.add_state_message(state, _last_result, step_info, use_vision)
input_messages = message_manager.get_messages()
model_output = await self.get_next_action(input_messages)


def get_next_action():
    structured_llm = llm.with_structured_output(self.AgentOutput, include_raw=True, method=self.tool_calling_method)
    response: dict[str, Any] = await structured_llm.ainvoke(input_messages)  # type: ignore
    parsed: AgentOutput | None = response['parsed']
    parsed.action = parsed.action[: self.max_actions_per_step]
    return parsed

async def agent_question(input_q, browser, browser_context):
    agent = Agent(task=input_q, llm=llm, browser=browser, controller=controller, browser_context=browser_context)
    history = await agent.run()
    # result = history.final_result()
    return history

async def test_highlight_elements():
    browser = Browser(config=BrowserConfig(headless=False, disable_security=True))


    async with await browser.new_context() as context:
        page = await context.get_current_page()
        # await page.goto('https://immobilienscout24.de')
        # await page.goto('https://help.sap.com/docs/sap-ai-core/sap-ai-core-service-guide/service-plans')
        # await page.goto('https://google.com/search?q=elon+musk')
        # await page.goto('https://kayak.com')
        # await page.goto('https://www.w3schools.com/tags/tryit.asp?filename=tryhtml_iframe')
        # await page.goto('https://dictionary.cambridge.org')
        # await page.goto('https://github.com')
        await page.goto('https://huggingface.co/')

        await asyncio.sleep(1)

        while True:
            try:
                # await asyncio.sleep(10)
                state = await context.get_state()

                with open('./tmp/page.json', 'w') as f:
                    json.dump(
                        ElementTreeSerializer.dom_element_node_to_json(state.element_tree),
                        f,
                        indent=1,
                    )

                # await time_execution_sync('highlight_selector_map_elements')(
                # 	browser.highlight_selector_map_elements
                # )(state.selector_map)

                # Find and print duplicate XPaths
                xpath_counts = {}
                if not state.selector_map:
                    continue
                for selector in state.selector_map.values():
                    xpath = selector.xpath
                    if xpath in xpath_counts:
                        xpath_counts[xpath] += 1
                    else:
                        xpath_counts[xpath] = 1

                print('\nDuplicate XPaths found:')
                for xpath, count in xpath_counts.items():
                    if count > 1:
                        print(f'XPath: {xpath}')
                        print(f'Count: {count}\n')

                print(list(state.selector_map.keys()), 'Selector map keys')
                print(state.element_tree.clickable_elements_to_string())

                # result = await agent_question(input_q="click on search button, and search qwen, click on community", browser=browser, browser_context=context)
                # result = await agent_question(input_q="find search button", browser=browser, browser_context=context)

                breakpoint()
                action = input('Select next action: ')

                await time_execution_sync('remove_highlight_elements')(context.remove_highlights)()

                node_element = state.selector_map[int(action)]

                # check if index of selector map are the same as index of items in dom_items

                await context._click_element_node(node_element)

            except Exception as e:
                print(e)


asyncio.run(test_highlight_elements())
