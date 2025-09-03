# import os
# import subprocess
# from models.AgentBase import AgentBase
# from models.Action import Action
# from models.BackendResponse import BackendResponse
# from agents.GitOpsAgent.git_ops_agent_prompt import GIT_OPS_AGENT_PROMPT

# class GitOpsAgent(AgentBase):
#     def __init__(self):
#         self.working_directory = None

#     @property
#     def system_prompt(self) -> str:
#         return GIT_OPS_AGENT_PROMPT

#     def execute_action(self, action: Action) -> BackendResponse:
#         action_name = action.name
#         parameters = action.parameters

#         def get_param(name: str) -> str:
#             param = next((p for p in parameters if p.field == name), None)
#             return param.value if param else ""

#         def run_git_command(args: list[str]) -> BackendResponse:
#             try:
#                 result = subprocess.run(
#                     args,
#                     cwd=self.working_directory,
#                     capture_output=True,
#                     text=True,
#                     check=True
#                 )
#                 return BackendResponse(
#                     success=True,
#                     entity="git",
#                     message=result.stdout.strip(),
#                     data={"console_message":result.stdout.strip()}
#                 )
#             except subprocess.CalledProcessError as e:
#                 return BackendResponse(
#                     success=False,
#                     entity="git",
#                     message=e.stderr.strip() or "Git command failed.",
#                     data={"console_message":e.stderr.strip()}
#                 )

#         # Set working directory (bypass protection)
#         if action_name == "SetWorkingDirectory":
#             path = get_param("directory_path")
#             abs_path = os.path.abspath(path)
#             if os.path.isdir(abs_path):
#                 self.working_directory = abs_path
#                 return BackendResponse(
#                     success=True,
#                     entity="directory",
#                     message=f"Working directory set to '{abs_path}'",
#                     data={"working_directory": abs_path}
#                 )
#             else:
#                 return BackendResponse(
#                     success=False,
#                     entity="directory",
#                     message=f"'{path}' is not a valid directory.",
#                     data={}
#                 )

#         # Block all git actions unless working_directory is set
#         if not self.working_directory:
#             return BackendResponse(
#                 success=False,
#                 entity="git",
#                 message="Working directory is not set. Please set it before using Git commands.",
#                 data={}
#             )

#         # Git Actions
#         if action_name == "GitInit":
#             return run_git_command(["git", "init"])

#         elif action_name == "GitStatus":
#             return run_git_command(["git", "status"])

#         elif action_name == "GitCheckoutBranch":
#             branch_name = get_param("branch_name")
#             return run_git_command(["git", "checkout", branch_name])
        
#         elif action_name == "GitBranch":
#             return run_git_command(["git", "branch"])

#         elif action_name == "GitCreateBranch":
#             branch_name = get_param("branch_name")
#             return run_git_command(["git", "checkout", "-b", branch_name])

#         elif action_name == "GitCommit":
#             commit_message = get_param("commit_message")
#             return run_git_command(["git", "commit", "-m", commit_message])

#         elif action_name == "GitPull":
#             return run_git_command(["git", "pull"])
        
#         elif action_name == "GitMerge":
#             source_branch = get_param("source_branch")
            
#             if not source_branch:
#                 return BackendResponse(
#                     success=False,
#                     entity="git",
#                     message="'source_branch' parameter is required.",
#                     data={}
#                 )
            
#             return run_git_command(["git", "merge", source_branch])

#         elif action_name == "GitPush":
#             return run_git_command(["git", "push"])

#         elif action_name == "GitAdd":
#             file_paths = get_param("file_paths")

#             if isinstance(file_paths, str):
#                 if file_paths.strip() == ".":
#                     return run_git_command(["git", "add", "."])
#                 # Single path as string
#                 abs_path = os.path.abspath(os.path.join(self.working_directory, file_paths))
#                 if not os.path.exists(abs_path):
#                     return BackendResponse(
#                         success=False,
#                         entity="git",
#                         message=f"File '{file_paths}' does not exist relative to working directory.",
#                         data={}
#                     )
#                 rel_path = os.path.relpath(abs_path, self.working_directory)
#                 return run_git_command(["git", "add", rel_path])

#             elif isinstance(file_paths, list) and file_paths:
#                 normalized_paths = []
#                 for path in file_paths:
#                     abs_path = os.path.abspath(os.path.join(self.working_directory, path))
#                     if not os.path.exists(abs_path):
#                         return BackendResponse(
#                             success=False,
#                             entity="git",
#                             message=f"File '{path}' does not exist relative to working directory.",
#                             data={}
#                         )
#                     rel_path = os.path.relpath(abs_path, self.working_directory)
#                     normalized_paths.append(rel_path)

#                 return run_git_command(["git", "add"] + normalized_paths)

#             return BackendResponse(
#                 success=False,
#                 entity="git",
#                 message="Invalid or missing file paths for GitAdd. Use '.' or provide valid paths relative to the working directory.",
#                 data={}
#             )

#         elif action_name == "GitReset":
#             reset_type = get_param("reset_type")
#             target_commit = get_param("target_commit")
#             if reset_type not in ["soft", "mixed", "hard"]:
#                 return BackendResponse(
#                     success=False,
#                     entity="git",
#                     message="Invalid reset type. Must be 'soft', 'mixed', or 'hard'.",
#                     data={}
#                 )
#             if not target_commit:
#                 return BackendResponse(
#                     success=False,
#                     entity="git",
#                     message="Missing target commit for reset.",
#                     data={}
#                 )
#             return run_git_command(["git", "reset", f"--{reset_type}", target_commit])

#         elif action_name == "GitCherryPick":
#             commit_hashes = get_param("commit_hashes")

#             if not commit_hashes:
#                 return BackendResponse(
#                     success=False,
#                     entity="git",
#                     message="Missing commit hashes for cherry-pick.",
#                     data={}
#                 )

#             if isinstance(commit_hashes, str):
#                 commit_hashes = [commit_hashes]

#             return run_git_command(["git", "cherry-pick"] + commit_hashes)
#         else:
#             return BackendResponse(
#                 success=False,
#                 entity="system",
#                 message=f"Unknown action: {action_name}",
#                 data=None
#             )
import json
import os
import shlex
import subprocess
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from agents.GitOpsAgent.git_ops_agent_prompt import GIT_OPS_AGENT_PROMPT
from colorama import Fore, Style


class GitOpsAgent(AgentBase):
    """An agent that centralises static git commands in a
    SUPPORTED_GIT_ACTIONS mapping and keeps explicit handlers only for the
    actions that need extra validation or parameters.
    """

    SUPPORTED_GIT_ACTIONS: dict[str, list[str]] = {
        "GitStatus": ["git", "status"],
        "GitBranch": ["git", "branch"],
        "GitPull": ["git", "pull"],
        "GitPush": ["git", "push"],
        "GitCherryPickContinue": ["git", "cherry-pick", "--continue"],
        "GitCherryPickAbort": ["git", "cherry-pick", "--abort"],
    }

    def __init__(self):
        self.working_directory: str | None = None

    @property
    def system_prompt(self) -> str:
        return GIT_OPS_AGENT_PROMPT

    def stream_output(self, action, output_type, data):
        """
        Print real-time output for an action with a clear prefix and color.
        output_type: 'stdout', 'stderr', 'web', etc.
        data: the output chunk/line
        """
        prefix = f"[AGENT OUTPUT] ({output_type})"
        if output_type == "stdout":
            print(f"{Fore.MAGENTA}{prefix}{Style.RESET_ALL} {data}", end="")
        elif output_type == "stderr":
            print(f"{Fore.RED}{prefix}{Style.RESET_ALL} {data}", end="")
        elif output_type == "web":
            print(f"{Fore.CYAN}{prefix}{Style.RESET_ALL} {data}", end="")
        else:
            print(f"{Fore.YELLOW}{prefix}{Style.RESET_ALL} {data}", end="")

    @staticmethod
    def _param(parameters: list, name: str, default: str | list | None = None):
        """Return parameter value from the Action parameters list."""
        param = next((p for p in parameters if p.field == name), None)
        return param.value if param else default

    def _run_git(self, args: list[str]) -> BackendResponse:
        """Execute a git CLI command inside the working directory."""
        try:
            result = subprocess.run(
                args,
                cwd=self.working_directory,
                capture_output=True,
                text=True,
                check=True,
            )
            return BackendResponse(
                success=True,
                entity="git",
                message=result.stdout.strip(),
                data={"console_message": result.stdout.strip()},
            )
        except subprocess.CalledProcessError as exc:
            return BackendResponse(
                success=False,
                entity="git",
                message=exc.stderr.strip() or "Git command failed.",
                data={"console_message": exc.stderr.strip()},
            )

    # ---------------------------------------------------------------------
    # Public – main entry point used by the orchestrator
    # ---------------------------------------------------------------------
    def execute_action(self, action: Action, output_callback=None) -> BackendResponse: 
        # Block git operations without a directory
        if action.name != "SetWorkingDirectory" and not self.working_directory:
            return BackendResponse(
                success=False,
                entity="git",
                message="Working directory is not set. Please set it before using Git commands.",
                data={},
            )
        cmd, error = self.build_git_command(action)
        if error:
            return error
        if cmd is None:
            # For SetWorkingDirectory, error is None but cmd is None, so return success
            return error
        import subprocess
        if output_callback:
            try:
                process = subprocess.Popen(
                    cmd,
                    cwd=self.working_directory,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                )
                # Stream stdout
                for line in process.stdout:
                    output_callback(action, "stdout", line)
                # Stream stderr
                for line in process.stderr:
                    output_callback(action, "stderr", line)
                process.wait()
                success = process.returncode == 0
                return BackendResponse(
                    success=success,
                    entity="git",
                    message=f"{' '.join(cmd)} finished with code {process.returncode}",
                    data={"returncode": process.returncode},
                )
            except Exception as exc:
                return BackendResponse(
                    success=False,
                    entity="git",
                    message=str(exc),
                    data={}
                )
        else:
            try:
                result = subprocess.run(
                    cmd,
                    cwd=self.working_directory,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return BackendResponse(
                    success=True,
                    entity="git",
                    message=result.stdout.strip(),
                    data={"console_message": result.stdout.strip()},
                )
            except subprocess.CalledProcessError as exc:
                return BackendResponse(
                    success=False,
                    entity="git",
                    message=exc.stderr.strip() or "Git command failed.",
                    data={"console_message": exc.stderr.strip()},
                )

    def build_git_command(self, action):
        import shlex
        name = action.name
        params = action.parameters
        if name in self.SUPPORTED_GIT_ACTIONS:
            return self.SUPPORTED_GIT_ACTIONS[name], None
        elif name == "GitCheckoutBranch":
            branch = self._param(params, "branch_name", "").strip()
            if not branch:
                return None, BackendResponse(success=False, entity="git", message="Missing 'branch_name' parameter.", data={})
            return ["git", "checkout", branch], None
        elif name == "GitCreateBranch":
            branch = self._param(params, "branch_name", "").strip()
            if not branch:
                return None, BackendResponse(success=False, entity="git", message="Missing 'branch_name' parameter.", data={})
            return ["git", "checkout", "-b", branch], None
        elif name == "GitDeleteBranch":
            branch = self._param(params, "branch_name", "").strip()
            force = self._param(params, "force", False)
            if not branch:
                return None, BackendResponse(
                    success=False,
                    entity="git",
                    message="Missing 'branch_name' parameter.",
                    data={}
                )
            if force in ("true", True, "1"):
                return ["git", "branch", "-D", branch], None
            return ["git", "branch", "-d", branch], None
        elif name == "GitAdd":
            file_paths = self._param(params, "file_paths", None)
            if not file_paths:
                return None, BackendResponse(success=False, entity="git", message="Invalid or missing file paths for GitAdd.", data={})
            if isinstance(file_paths, str):
                file_paths = [file_paths]
            rel_paths = []
            for path in file_paths:
                if path.strip() == ".":
                    return ["git", "add", "."], None
                abs_path = os.path.abspath(os.path.join(self.working_directory, path))
                if not os.path.exists(abs_path):
                    return None, BackendResponse(success=False, entity="git", message=f"File '{path}' does not exist relative to working directory.", data={})
                rel_paths.append(os.path.relpath(abs_path, self.working_directory))
            return ["git", "add"] + rel_paths, None
        elif name == "GitCommit":
            msg = self._param(params, "commit_message", "").strip()
            if not msg:
                return None, BackendResponse(success=False, entity="git", message="Missing 'commit_message' parameter.", data={})
            return ["git", "commit", "-m", msg], None
        elif name == "GitMerge":
            source = self._param(params, "source_branch", "").strip()
            if not source:
                return None, BackendResponse(success=False, entity="git", message="'source_branch' parameter is required.", data={})
            return ["git", "merge", source], None
        elif name == "GitReset":
            reset_type = self._param(params, "reset_type", "")
            target = self._param(params, "target_commit", "")
            if reset_type not in {"soft", "mixed", "hard"}:
                return None, BackendResponse(success=False, entity="git", message="Invalid reset type. Must be 'soft', 'mixed', or 'hard'.", data={})
            if not target:
                return None, BackendResponse(success=False, entity="git", message="Missing target commit for reset.", data={})
            return ["git", "reset", f"--{reset_type}", target], None
        elif name == "GitCherryPick":
            hashes = self._param(params, "commit_hashes", None)
            if not hashes:
                return None, BackendResponse(success=False, entity="git", message="Missing 'commit_hashes' for cherry-pick.", data={})
            if isinstance(hashes, str):
                import json
                try:
                    hashes = json.loads(hashes)
                except Exception:
                    hashes = [hashes]
            return ["git", "cherry-pick"] + hashes, None
        elif name == "GitLog":
            opts = self._param(params, "options", "--oneline -n 20")
            if isinstance(opts, str):
                opts_list = shlex.split(opts)
            else:
                opts_list = list(opts)
            return ["git", "log"] + opts_list, None
        elif name == "SetWorkingDirectory":
            path = self._param(params, "directory_path", "")
            abs_path = os.path.abspath(path)
            if not os.path.isdir(abs_path):
                return None, BackendResponse(success=False, entity="directory", message=f"'{path}' is not a valid directory.", data={})
            self.working_directory = abs_path
            return None, BackendResponse(success=True, entity="directory", message=f"Working directory set to '{abs_path}'", data={"working_directory": abs_path})
        else:
            return None, BackendResponse(success=False, entity="system", message=f"Unknown action: {name}", data=None)
