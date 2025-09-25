from models.Response import Response
from google import genai
from models import AgentBase
from models.BackendResponse import BackendResponse
from models.Action import Action
from models.ConversationState import ConversationState
from models.SessionMemory import SessionMemory
from colorama import Fore, Style

class ConversationManager:
    def __init__(self,llm_adapter, api_key: str, agent: AgentBase):
        self.memory = SessionMemory(agent.system_prompt)
        #self.client = genai.Client(api_key=api_key)
        self.agent = agent
        self.llm = llm_adapter
    def print_actions(self,actions):
        print(f"{Fore.YELLOW}[DEBUG] State:{self.memory.current_response.conversation_state}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[DEBUG] Actions:{Style.RESET_ALL}")
        if not actions:
            print(f"{Fore.RED}  No actions.{Style.RESET_ALL}")
            return

        for idx, action in enumerate(actions, start=1):
            print(f"  {Fore.CYAN}→ Action {idx}:{Style.RESET_ALL} {action.name}")
            if action.parameters:
                for param in action.parameters:
                    print(f"     {Fore.GREEN}• {param.field}{Style.RESET_ALL} = {param.value} ({param.type})")
            else:
                print(f"     {Fore.MAGENTA}(No params){Style.RESET_ALL}")

    # def send_message(self,user_input): # we can use different models here ? 
    #     self.memory.add("user", user_input)
    #     response = self.client.models.generate_content(
    #                     model="gemini-2.0-flash-lite", # gemini-2.0-flash-lite 
    #                     contents=self.memory.messages,
    #                     config={
    #                         "response_mime_type": "application/json",
    #                         "response_schema": Response,
    #                     },
    #                 )
    #     self.memory.current_response = response.parsed
    #     self.memory.add("model", response.text)     
    #     print(f"{Fore.GREEN}Gemini:{Style.RESET_ALL} {self.memory.current_response.text}\n")
    #     self.print_actions(self.memory.current_response.actions)
    #     return response

    def send_message(self, user_input: str):
        self.memory.add("user", user_input)           
        messages = self.memory.messages               
        response = self.llm.complete(messages, response_model=Response)  
        self.memory.current_response = response
        self.memory.add("model", response.text)
        print(f"{Fore.GREEN}Model:{Style.RESET_ALL} {response.text}\n")
        self.print_actions(response.actions)
        return response

    def action_is_allowed(self):
        # Develop some logic to check if a certain action is allowed. 
        # To do this, we can check what action is going to be executed.
        # Leave it as True just for the moment
        return True

    def execute_action(self, action: Action) -> BackendResponse:
        result = self.agent.execute_action(action, output_callback=self.agent.stream_output)

        if result.success and result.data:
            self.memory.add_entity(result.entity, result.data)

        return result
    
    def retrieve_user_data(self):
        action_results = []
        response = self.memory.current_response
        for action in response.actions:
            if not self.action_is_allowed():
                continue    
            action_result = self.execute_action(action)
            action_results.append(
                {
                    "action_executed" : action.name,
                    "action_result" : action_result.success,
                    "data" : action_result.data
                }
            )
        return action_results
    
    def execute_user_requested_actions(self):
        action_results = []
        response = self.memory.current_response
        for action in response.actions:
            if not self.action_is_allowed():
                continue    
            action_result = self.execute_action(action)
            action_results.append(
                {
                    "action_executed" : action.name,
                    "action_result" : action_result.success,
                    "data" : action_result.data
                }
            )
        return action_results

    def retrieve_conversation_data(self):
        action_results = []
        response = self.memory.current_response
        for action in response.actions:
            if not self.action_is_allowed():
                continue    
            param = next((p for p in action.parameters if p.field == "entity_name"), None)
            action_result = self.memory.retrieve_known_entities(param.value)
            action_results.append(action_result)
        return action_results

    def apply_actions(self):
        response = self.memory.current_response
        conversation_state = response.conversation_state
        if conversation_state == ConversationState.RETRIEVING_USER_DATA:
            user_data_result = self.retrieve_user_data()
            if len(user_data_result)>0:
                self.send_message(f"This is not the user. This is a backend response for you to have more context : \n {user_data_result}")
        elif conversation_state == ConversationState.EXECUTING_ACTIONS:
            user_requested_action_results = self.execute_user_requested_actions()
            if len(user_requested_action_results)>0:
                self.send_message(f"This is not the user. This is a backend response for you to have more context : \n {user_requested_action_results}")
        elif conversation_state == ConversationState.RETRIEVE_CONVERSATION_DATA:
            conversation_data = self.retrieve_conversation_data()
            if len(conversation_data)>0:
                self.send_message(f"This is not the user. This is the conversation data you just requested : \n {conversation_data}")
            return 

    def handle_waiting_confirmation(self):
        """Delegate proposal rendering to the agent (no execute_action here)."""
        response = self.memory.current_response
        if not response or not response.actions:
            return

        for action in response.actions:
            if not self.action_is_allowed():
                continue

            # Let the agent build the confirmation payload
            proposal: BackendResponse = self.agent.wait_confirmation_actions(action, None)

            # Persist and show
            if proposal and proposal.success and proposal.data:
                self.memory.add_entity(proposal.entity, proposal.data)

            if proposal and proposal.message:
                print(f"{Fore.BLUE}PROPOSAL{Style.RESET_ALL}\n{proposal.message}\n")
    def start_conversation(self):

        while True:
            if self.memory.current_response is None or self.memory.current_response.conversation_state != ConversationState.RETRIEVING_USER_DATA:
                user_input = input("User : ").strip()
                if user_input.lower() in {"exit", "quit"}:
                    break
            
            self.send_message(user_input)   
            self.apply_actions()
            # If we are waiting for confirmation, we may need to show user some information that LLM wants to display
            if self.memory.current_response.conversation_state == ConversationState.WAITING_CONFIRMATION:
                self.handle_waiting_confirmation()
