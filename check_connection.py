"""Inspect readiness without sending a project or generating tokens."""
import backend,connection,gemma_context,peers_runtime
if __name__=='__main__':
    print('Using profile',backend.load()['profile'])
    with connection.gateway() as port:
        loaded=gemma_context.check(port)
        peers_runtime.admit(loaded)
        print('SSH and model state checks passed. No inference requested.')
