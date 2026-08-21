---
name: device-panel-workflow
description: 设备面板生成工作流，支持先出效果图再等确认生成真实代码
tags: [spatial, device-panel, workflow]
type: workflow
entry: workflow/index.py
trigger:
  keywords: [设备面板, 设备总览, 设备列表]
  intent: generate_device_panel
inputs:
  - name: sceneId
    type: string
    required: false
    description: 场景 ID
  - name: focusTypes
    type: string[]
    required: false
    description: 关注的设备本体类型
outputs:
  - type: mockup
    path: mockup.html
  - type: file
    path: src/components/DevicePanel.tsx
  - type: file
    path: lib/generated-panels.ts
---

# 设备面板生成工作流

当用户要求做"设备面板/设备总览/设备列表"时，不要直接写代码。按以下顺序执行：

1. 调用本 skill 的 workflow 入口，传入用户意图和参数
2. workflow 会先查本体定义，确定有哪些设备类型
3. 生成 `mockup.html` 静态效果图
4. 等用户确认后，再生成真实面板代码
