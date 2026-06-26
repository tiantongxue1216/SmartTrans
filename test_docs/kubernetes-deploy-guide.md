# Kubernetes Cluster Deployment Guide

## Overview

This document provides a comprehensive guide for deploying a production-ready Kubernetes cluster. It covers the installation, configuration, and management of Kubernetes components including the control plane, worker nodes, and networking.

## Prerequisites

Before you begin, ensure you have the following:

- **Minimum 2 nodes** with Ubuntu 22.04 LTS or CentOS 8
- **4 GB RAM** per node (8 GB recommended)
- **2 CPUs** per node (4 CPUs recommended)
- **20 GB disk space** per node
- **Full network connectivity** between all nodes
- **Root or sudo access** on all nodes

## Architecture

The cluster follows a standard control plane and worker node architecture:

```
┌─────────────────────┐
│   Control Plane     │
│  ┌───────────────┐  │
│  │   API Server   │  │
│  │   Controller   │  │
│  │   Scheduler    │  │
│  │   etcd         │  │
│  └───────────────┘  │
└─────────────────────┘
          │
    ┌─────┴─────┐
    │           │
┌───▼───┐   ┌───▼───┐
│Worker │   │Worker │
│ Node1 │   │ Node2 │
└───────┘   └───────┘
```

## Step 1: Install Container Runtime

Kubernetes requires a container runtime. We recommend using **containerd**:

```bash
# Install containerd
sudo apt-get update
sudo apt-get install -y containerd

# Configure containerd
sudo mkdir -p /etc/containerd
containerd config default | sudo tee /etc/containerd/config.toml

# Restart containerd
sudo systemctl restart containerd
```

## Step 2: Install kubeadm, kubelet, and kubectl

```bash
# Add Kubernetes apt repository
sudo apt-get update
sudo apt-get install -y apt-transport-https ca-certificates curl

# Download and add the Google Cloud public signing key
sudo curl -fsSLo /usr/share/keyrings/kubernetes-archive-keyring.gpg \
  https://packages.cloud.google.com/apt/doc/apt-key.gpg

echo "deb [signed-by=/usr/share/keyrings/kubernetes-archive-keyring.gpg] \
  https://apt.kubernetes.io/ kubernetes-xenial main" | \
  sudo tee /etc/apt/sources.list.d/kubernetes.list

# Install kubeadm, kubelet, kubectl
sudo apt-get update
sudo apt-get install -y kubelet kubeadm kubectl
sudo apt-mark hold kubelet kubeadm kubectl
```

## Step 3: Initialize the Control Plane

```bash
# Initialize the cluster with a pod network CIDR
sudo kubeadm init --pod-network-cidr=10.244.0.0/16

# Configure kubectl for the current user
mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config
```

## Step 4: Install a Pod Network Add-on

We recommend using **Flannel** for simplicity:

```bash
kubectl apply -f https://raw.githubusercontent.com/flannel-io/flannel/master/Documentation/kube-flannel.yml
```

## Step 5: Join Worker Nodes

On each worker node, run the join command displayed by `kubeadm init`:

```bash
sudo kubeadm join <control-plane-ip>:6443 \
  --token <token> \
  --discovery-token-ca-cert-hash sha256:<hash>
```

## Cluster Management Commands

| Command | Description |
|---------|-------------|
| `kubectl get nodes` | List all nodes in the cluster |
| `kubectl get pods -A` | List all pods across all namespaces |
| `kubectl describe node <name>` | Show detailed node information |
| `kubectl logs <pod-name>` | View pod logs |
| `kubectl apply -f <file>` | Apply a configuration file |

## Troubleshooting

### Common Issues

1. **Node Not Ready**: Check if the pod network add-on is installed correctly.
2. **kubelet Not Running**: Verify the kubelet service status with `systemctl status kubelet`.
3. **DNS Resolution Failed**: Ensure CoreDNS pods are running: `kubectl get pods -n kube-system`.

### Logging

To collect diagnostic information:

```bash
# Collect cluster information
kubectl cluster-info dump > cluster-dump.log

# Collect kubelet logs
journalctl -u kubelet > kubelet.log
```

## References

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [kubeadm Reference](https://kubernetes.io/docs/reference/setup-tools/kubeadm/)
- [containerd Documentation](https://containerd.io/docs/)
