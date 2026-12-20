# Local coding desk • Version 1 candidate • Milestone A.1

The Next.js content profile supports single-package Next.js 14 projects on Node 24, including projects that render Markdown or MDX. It keeps npm installation, offline checks and preview authorization separate. The browser preview uses the existing private gateway. No new public listener or database is needed.

## Try the content profile

1. Follow the [operating guide](docs/index.html#next) and select the intended workspace.
2. In SMARTINI’s Coding send `environment`. Check the package versions and lock status.
3. Use `install next dependencies` for a matching version 3 lock. Only if the repository has no usable lock, consider `resolve next dependencies` after reviewing the manifest. The resolved lock stays in the project cache.
4. Send `check next` or `start next preview`. Review the owner prompt for each action. Inspect the Environment source in Agent Traffic.
5. Send `stop environment` when done. A preview is an isolated production snapshot. Rebuild it after source changes.

The code for the profile is in platform/control/next_profile.py and next_probe.js. The stages are logged separately from agent tasks. Use examples/next-profile-trial as a standalone project root to exercise the sample. The bundled npm lock uses the versions resolved during the isolated trial, with the example package name restored. The trial's exact branch and database are not required.

The validation/ directory contains the environment run summaries and regression inventory. The dedicated installer was staged without starting services. The snapshot does not constitute a hosted deployment, a security certification or permission to publish a third-party project.

Start with [the installation and operating guide](docs/index.html). Open the file in a browser directly or publish the docs directory on GitHub Pages. No build step is required.

* platform/ contains the shared-host application source, tests, historical experiments and migration scripts. Do not execute every script. Use the root installation guide instead of historical READMEs.
* install/ contains the dedicated Linux staging utility, separate resource policy, service units and pinned image references.
* examples/expense-validation/ contains the seven files after the Health benchmark. They are separate from the starter in platform/control/expense/.
* docs/ contains only the static public guide. Keep runtime data and private configuration outside this repository.

Run `python3 -B install/test_stage.py` from the extracted directory before installation. This test makes a disposable tree, never provisions a service and never performs a Git operation. Use a new dedicated user on an isolated Linux host. The installer refuses an existing installation. No production credentials, model weights, Git metadata, project databases or SMARTINI meeting stack are distributed.

The shared installation was exercised on the UM870. Fresh staging passed on Linux. A complete second-host deployment and real Git publication remain unverified. Review code and third-party terms before distribution.

