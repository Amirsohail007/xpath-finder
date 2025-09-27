from browser_use.agent.prompts import AgentMessagePrompt, SystemPrompt
from browser_use.agent.message_manager.service import MessageManager
from browser_use.controller.service import Controller
# from browser_use.utils.element_tree_serializer import ElementTreeSerializer
from browser_use.browser.browser import Browser, BrowserConfig
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import asyncio
import json
import traceback
import logging

from browser_use.agent.views import (
	ActionResult,
	AgentError,
    AgentOutput)


logger = logging.getLogger(__name__)
load_dotenv()

llm = ChatOpenAI(model='gpt-4o')


async def test_llm_element_interaction():
    browser = Browser(config=BrowserConfig(headless=False, disable_security=True))
    
    # Initialize controller and message components
    controller = Controller()
    ActionModel = controller.registry.create_action_model()
    AgentOutputObj = AgentOutput.type_with_custom_actions(ActionModel)
    # action_registry = controller.registry
    # AgentOutputObj = controller.registry.create_action_model()
    _last_result = None
    step_info = None
    use_vision = True
    tool_calling_method = 'function_calling'
    max_actions_per_step = 10
    model_output = None
    consecutive_failures = 0

    async with await browser.new_context() as context:
        message_manager = MessageManager(
            llm=llm,
            task="click on search and search openai",
            action_descriptions=controller.registry.get_prompt_description(),
            system_prompt_class=SystemPrompt,
            max_input_tokens=128000,
            include_attributes=[
                'title', 'type', 'name', 'role', 'tabindex',
                'aria-label', 'placeholder', 'value', 'alt', 'aria-expanded', 'class', 'id',
            ],
            max_error_length=400,
            max_actions_per_step=max_actions_per_step,  # Limit actions per step for testing
			message_context=None,
			sensitive_data=None,
        )

        page = await context.get_current_page()
        await page.goto('https://huggingface.co/')

        for step in range(max_actions_per_step):  # Limit to 5 steps for testing
            try:
                state = await context.get_state()
                
                # # Create message prompt with current state
                # prompt = AgentMessagePrompt(
                #     state=state,
                #     result=None,
                #     include_attributes=message_manager.include_attributes,
                #     max_error_length=message_manager.max_error_length,
                # )
                
                # # Get formatted messages
                # messages = [
                #     SystemPrompt,
                #     prompt.get_user_message(use_vision=False)
                # ]
                message_manager.add_state_message(state, _last_result, step_info, use_vision)
                input_messages = message_manager.get_messages()
                
                try:
                    structured_llm = llm.with_structured_output(AgentOutputObj, include_raw=True, method=tool_calling_method)
                    response = await structured_llm.ainvoke(input_messages)  # type: ignore
                    parsed = response['parsed']
                    
                    if parsed is None:
                        raise ValueError('Could not parse response.')

                    parsed.action = parsed.action[: max_actions_per_step]
                    model_output = parsed


                    message_manager._remove_last_state_message()
                    message_manager.add_model_output(model_output)
                    consecutive_failures += 0
                except Exception as e:
                    message_manager._remove_last_state_message()
                    consecutive_failures += 1

                    include_trace = logger.isEnabledFor(logging.DEBUG)
                    error_msg = AgentError.format_error(e, include_trace=include_trace)
                    error_result = [ActionResult(error=error_msg, include_in_memory=True)]
                    _last_result = error_result
                    # raise e
                finally:
                    actions = [a.model_dump(exclude_unset=True) for a in model_output.action] if model_output else []
                    # if not result:
                    #     continue
                    for action in actions:
                        for element_type, element_action in action.items():
                            action[element_type]['selector'] = state.selector_map[element_action['index']].get_advanced_css_selector()
                            # selector = state.selector_map[actions[0]['input_text']['index']].get_advanced_css_selector()
                    breakpoint()
               

                await asyncio.sleep(3)  # Pause between steps

            except Exception as e:
                print(traceback.format_exc())
                print(f"❌ Step failed: {str(e)}")
                continue


if __name__ == "__main__":
    asyncio.run(test_llm_element_interaction())
