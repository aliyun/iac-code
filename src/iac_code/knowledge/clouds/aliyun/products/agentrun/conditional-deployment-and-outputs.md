# 条件创建与结果引用

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的按环境选择性创建与创建结果引用；通用条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，已核实的输出属性见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)。

## 何时采用条件创建

- **按环境选择性创建**：为每个环境值声明对应条件（例如用 `Fn::Equals` 比较环境参数与环境值），资源与引用该资源的输出声明相同 `Condition`，避免输出引用未创建的资源。
- **每次都需要创建**：可省略环境参数、`Conditions` 及资源/输出上的 `Condition`，不要为了“看起来更完整”而添加无用户要求的环境分支。

## 依赖与最短片段

条件、资源、参数必须在同一模板中声明；以下片段只展示关联关系，`CreateTemplate` 已在 `Conditions` 中声明，`TemplateName` 为已声明参数：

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

- 已核实的 `Fn::GetAtt` 输出属性仅 `TemplateArn`、`TemplateId`、`TemplateName`；引用该资源的输出限于这三者。
- 该资源 `Ref` 的返回值未经官方摘要确认：需要时按[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)查询官方 schema，不得假设 `Ref` 等价于某个 `Fn::GetAtt` 属性。
- 输出属性 `TemplateName` 与输入属性 `Properties.TemplateName` 同名但位置不同：前者用 `Fn::GetAtt` 获取，后者在 `Properties` 中声明，核对时不要混淆。
