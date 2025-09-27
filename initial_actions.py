from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from browser_use import Agent

load_dotenv()
llm = ChatOpenAI(model='gpt-4o')

initial_actions = [
	{'open_tab': {'url': 'https://www.google.com'}},
	{'open_tab': {'url': 'https://en.wikipedia.org/wiki/Randomness'}},
	{'scroll_down': {'amount': 1000}},
	# {"extract_content":{"goal":"all links present on the page"}},
# 	{"extract_content":{"goal":"What theories are displayed on the page?"}},
# 	{"click_element":{"index":45}},
]
agent = Agent(
	# task='What theories are displayed on the page?, then go to Talk page, exit.',
	task='open https://en.wikipedia.org/wiki/Randomness, and tell me What theories are displayed on the page?, then go to Talk page, exit.',
	# initial_actions=initial_actions,
	llm=llm,
)


async def main():
	result = await agent.run(max_steps=10)
	breakpoint()

if __name__ == '__main__':
	import asyncio

	asyncio.run(main())
