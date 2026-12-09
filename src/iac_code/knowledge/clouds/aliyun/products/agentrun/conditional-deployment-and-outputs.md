# 条件创建与结果引用

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的按环境选择性创建与创建结果引用；通用条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 是否按环境创建

- 按环境选择性创建：为每个环境值声明对应条件（`Fn::Equals` 比较环境参数与环境值），资源与引用该资源的输出声明相同 `Condition`，避免引用未创建的资源。
- 每次都需要创建：可省略环境参数、`Conditions` 及资源/输出上的 `Condition`。
- 最短局部片段：带条件的资源（条件 `CreateTemplate` 已在 `Conditions` 中声明，`TemplateName` 为已声明参数）：

```json
"AgentTemplate": {
  "Type": "ALIYUN::AgentRun::Template",
  "Condition": "CreateTemplate",
  "Properties": {"TemplateName": {"Ref": "TemplateName"}}
}
```

  引用该资源的输出声明相同条件：

```json
"AgentTemplateId": {
  "Condition": "CreateTemplate",
  "Value": {"Fn::GetAtt": ["AgentTemplate", "TemplateId"]}
}
```

## 结果引用边界

- 已核实的 `Fn::GetAtt` 输出属性仅 `TemplateArn`、`TemplateId`、`TemplateName`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)），引用该资源的输出限于这三者。
- 该资源 `Ref` 的返回值未经官方摘要确认：需要时查询官方 schema，不得假设 `Ref` 等价于某个 `Fn::GetAtt` 属性。
- 输出属性 `TemplateName` 与输入属性 `Properties.TemplateName` 同名但位置不同：前者用 `Fn::GetAtt` 获取，后者在 `Properties` 中声明，核对时不要混淆。
