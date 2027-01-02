# Runs in a container

Read this before you offer the container, set it up or make a run in it.

## The offer

In these words, or in the user's language:

> To prove this change, a fresh agent has to work on its own with a shell. On
> your machine it can reach your files and may load your connectors, which
> can distort the result. In a container it gets only copies of the sample
> repository and the text under test. It still has network access and its own
> token.
>
> - **Set up a container (Recommended):** once, in `~/.agent-runs` or a folder
>   you name. I build an image; you create a token, unless the folder has one.
> - **Stay on the host:** no setup, and I won't ask again in this repository.

After a no, write a project memory note that guideline runs of this
repository stay on the host, and make this change's runs there.

## The setup

The folder holds the token and one image file per repository:

```text
<folder>/claude.env
<folder>/images/<repository>/Dockerfile
```

It lies outside every repository, so that no commit can take the token. Use
what is there already, and change a file you find there only after the user
has seen the change.

1. **The token is the user's to create.** Without a `claude.env`, ask them to
   run `claude setup-token` in their own terminal and to write the result into
   that file as `CLAUDE_CODE_OAUTH_TOKEN=<token>`, or an
   `ANTHROPIC_API_KEY=<key>`.
2. **The `Dockerfile`**, with the tools the repository's tasks need added to
   the packages:

   ```dockerfile
   FROM node:22-trixie-slim
   RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates ripgrep procps \
    && rm -rf /var/lib/apt/lists/*
   ARG CLAUDE_VERSION
   RUN npm install -g @anthropic-ai/claude-code@$CLAUDE_VERSION
   RUN mkdir /work && chown node:node /work
   USER node
   RUN git config --global user.name agent \
    && git config --global user.email agent@example.com \
    && git config --global --add safe.directory '*'
   WORKDIR /work
   ```

3. **Build it and make one short run**, such as the task "Say hello". Once
   that has worked, and not before, write a project memory note that names the
   folder and the image: a note of a container that never ran sends every
   later session to it.

Where the folder is named but has no `Dockerfile` for this repository, do 2
and 3 without a new offer: the user has chosen already.

## A run

Build the image before the change's first run, with the version that
`claude --version` prints on the host. Nothing changed means nothing to wait
for. The change's later runs use that image as it is, so that the old text
and the new run on the same one.

```bash
docker build -t agent-runs-<repository> \
  --build-arg CLAUDE_VERSION=<version> <folder>/images/<repository>

docker run --rm --init --env-file <folder>/claude.env \
  -v "<clone>:/src:ro" agent-runs-<repository> \
  bash -c 'cp -r /src/. /work && exec claude -p "$0" --setting-sources project --model <model> --output-format stream-json --verbose --dangerously-skip-permissions' \
  "<task>" > <transcript>
```

- Mount the clone read-only, as above, and nothing else of the user's. A
  plugin's own text is a second mount, `-v "<plugin clone>:/plugin:ro"`, with
  `--plugin-dir /plugin`.
- `--dangerously-skip-permissions` belongs in the container alone.
- In Git Bash on Windows, set `MSYS_NO_PATHCONV=1` and write the paths as
  `C:/...`: it rewrites `/src` otherwise.
- With Podman the commands are the same, as `podman`.

The container does not hold back everything: the agent has the network and
can read its own token, and two runs of one text still differ.
