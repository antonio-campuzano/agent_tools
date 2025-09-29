import uuid
from models.Response import Response
from google import genai
from models import AgentBase
from models.BackendResponse import BackendResponse
from models.Action import Action
from models.ConversationState import ConversationState
from models.SessionMemoryV2 import SessionMemoryV2
from colorama import Fore, Style
import threading
import queue

class ConversationManagerService:
    def __init__(self,llm_adapter, agent: AgentBase):
        self.memory = SessionMemoryV2()
        self.agent = agent
        self.llm = llm_adapter
        
        # --- Async infrastructure ---
        self._task_queue: queue.Queue = queue.Queue()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    def print_actions(self,actions,conversation_id: str):
        print(f"{Fore.YELLOW}[DEBUG] State:{self.memory.get_session_last_response(conversation_id).conversation_state}{Style.RESET_ALL}")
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

    def send_message(self, user_input: str, conversation_id: str):
        self.memory.add("user", conversation_id, user_input)
        messages = self.memory.get_session_messages(conversation_id)
        response = self.llm.complete(messages, response_model=Response)
        #generate random guid 
        r_guid = str(uuid.uuid4())
        #add this guid as response identifier
        response.id = r_guid
        self.memory.set_session_response(conversation_id, response)
        self.memory.add("model", conversation_id, response.text)
        print(f"{Fore.GREEN}Model:{Style.RESET_ALL} {response.text}\n")
        self.print_actions(response.actions, conversation_id)
        return response

    def action_is_allowed(self):
        # Develop some logic to check if a certain action is allowed. 
        # To do this, we can check what action is going to be executed.
        # Leave it as True just for the moment
        return True

    def execute_action(self, conversation_id: str, action: Action) -> BackendResponse:
        result = self.agent.execute_action(action, output_callback=self.agent.stream_output)

        if result.success and result.data:
            self.memory.add_entity(result.entity, conversation_id, result.data)

        return result
    
    def retrieve_user_data(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue
            action_result = self.execute_action(conversation_id, action)
            action_results.append(
                {
                    "action_executed" : action.name,
                    "action_result" : action_result.success,
                    "data" : action_result.data
                }
            )
        return action_results
    
    def execute_user_requested_actions(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue
            action_result = self.execute_action(conversation_id, action)
            action_results.append(
                {
                    "action_executed" : action.name,
                    "action_result" : action_result.success,
                    "data" : action_result.data
                }
            )
        return action_results

    def retrieve_conversation_data(self, conversation_id: str):
        action_results = []
        response = self.memory.get_session_last_response(conversation_id)
        for action in response.actions:
            if not self.action_is_allowed():
                continue    
            param = next((p for p in action.parameters if p.field == "entity_name"), None)
            action_result = self.memory.retrieve_known_entities(conversation_id, param.value)
            action_results.append(action_result)
        return action_results

    def apply_actions(self, conversation_id: str):
        response = self.memory.get_session_last_response(conversation_id)
        conversation_state = response.conversation_state
        if conversation_state == ConversationState.RETRIEVING_USER_DATA:
            user_data_result = self.retrieve_user_data(conversation_id)
            if len(user_data_result)>0:
                self.send_message(f"This is not the user. This is a backend response for you to have more context : \n {user_data_result}",conversation_id)
        elif conversation_state == ConversationState.EXECUTING_ACTIONS:
            user_requested_action_results = self.execute_user_requested_actions(conversation_id)
            if len(user_requested_action_results)>0:
                self.send_message(f"This is not the user. This is a backend response for you to have more context : \n {user_requested_action_results}",conversation_id)
        elif conversation_state == ConversationState.RETRIEVE_CONVERSATION_DATA:
            conversation_data = self.retrieve_conversation_data(conversation_id)
            if len(conversation_data)>0:
                self.send_message(f"This is not the user. This is the conversation data you just requested : \n {conversation_data}",conversation_id)
            return

    def handle_waiting_confirmation(self, conversation_id: str):
        """Delegate proposal rendering to the agent (no execute_action here)."""
        response = self.memory.get_session_last_response(conversation_id)
        if not response or not response.actions:
            return

        for action in response.actions:
            if not self.action_is_allowed():
                continue

            # Let the agent build the confirmation payload
            proposal: BackendResponse = self.agent.wait_confirmation_actions(action, None)

            # Persist and show
            if proposal and proposal.success and proposal.data:
                self.memory.add_entity(proposal.entity, conversation_id, proposal.data)

            if proposal and proposal.message:
                print(f"{Fore.BLUE}PROPOSAL{Style.RESET_ALL}\n{proposal.message}\n")
            proposal.conversation_id = conversation_id
            return proposal

    # def send_user_input(self,user_input):
    #     # start conversation and generate an id
    #     #generate guid for conversation id
    #     conversation_id = str(uuid.uuid4())
    #     self.memory.start_session(conversation_id,self.agent.system_prompt)
    #     # take all conversation history from memory
    #     # send input to llm
    #     self.send_message(user_input,conversation_id)   
    #     self.apply_actions(conversation_id)
    #     while self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.RETRIEVING_USER_DATA:
    #         self.apply_actions(conversation_id)
    #     if self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.WAITING_CONFIRMATION:
    #         return self.handle_waiting_confirmation(conversation_id)

    def _run_conversation_flow(self, conversation_id: str, user_input: str):
            """
            Internal: performs what start_conversation previously did (blocking),
            now executed inside a background thread.
            """
            try:
                self.send_message(user_input, conversation_id)
                self.apply_actions(conversation_id)
                while self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.RETRIEVING_USER_DATA:
                    self.apply_actions(conversation_id)

                if self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.WAITING_CONFIRMATION:
                    self.handle_waiting_confirmation(conversation_id)
            except Exception as ex:
                # Store a minimal failed response so polling endpoints can show error
                self.memory.add("model", conversation_id, f"[ERROR] {ex}")

    def _worker_loop(self):
        while True:
            item = self._task_queue.get()
            if item is None:
                break
            conversation_id, user_input = item
            self._run_conversation_flow(conversation_id, user_input)
            self._task_queue.task_done()

    def start_conversation_async(self, user_input: str) -> str:
        """
        NON-blocking: creates a conversation id, enqueues processing,
        returns the id immediately.
        """
        conversation_id = str(uuid.uuid4())
        self.memory.start_session(conversation_id, self.agent.system_prompt)
        # Mark initial placeholder so status endpoint can show something
        self.memory.add("user", conversation_id, user_input)
        # Enqueue background job
        self._task_queue.put((conversation_id, user_input))
        return conversation_id

    def send_message_async(self, user_input: str, conversation_id: str) -> str:
        # Enqueue background job
        self._task_queue.put((conversation_id, user_input))
        return conversation_id

    # (Keep the existing synchronous start_conversation if still needed)
    # def start_conversation(self,user_input):
    #     # existing synchronous behavior unchanged
    #     conversation_id = str(uuid.uuid4())
    #     self.memory.start_session(conversation_id,self.agent.system_prompt)
    #     self.send_message(user_input,conversation_id)
    #     self.apply_actions(conversation_id)
    #     while self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.RETRIEVING_USER_DATA:
    #         self.apply_actions(conversation_id)
    #     if self.memory.get_session_last_response(conversation_id).conversation_state == ConversationState.WAITING_CONFIRMATION:
    #         return self.handle_waiting_confirmation(conversation_id)
    #     return conversation_id  # (optional: return something consistent)

    def shutdown(self):
        self._task_queue.put(None)
        self._worker_thread.join()