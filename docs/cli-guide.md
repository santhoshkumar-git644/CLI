# CLI Guide

## Basic Commands

Initialize config:
```bash
devsearch config init
```

Index a directory:
```bash
devsearch index build .
```

View index stats:
```bash
devsearch index stats
```

Search content:
```bash
devsearch search "def execute"
```

Search by filename:
```bash
devsearch search "test_" -t filename
```

Search by regex:
```bash
devsearch search "def test_.*" -t regex
```
