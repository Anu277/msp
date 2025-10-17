FROM gitpod/workspace-full

# Install additional tools if needed
RUN sudo apt-get update && \
    sudo apt-get install -y postgresql-client && \
    sudo rm -rf /var/lib/apt/lists/*