# 条件创建与结果引用

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的按环境选择性创建、输入绑定与创建结果引用；同一栈需要多种沙箱能力、要拆分多个不同类型模板时，见[多场景沙箱选型与条件创建](knowledge://clouds/aliyun/products/agentrun/multi-scenario-sandbox-selection-and-conditional-creation.md)。通用条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 是否按环境创建

- 按环境选择性创建：为每个环境值声明对应条件（`Fn::Equals` 比较环境参数与环境值），资源与引用该资源的输出声明相同 `Condition`，避免引用未创建的资源。
- 每次都需要创建：可省略环境参数、`Conditions` 及资源/输出上的 `Condition`。
- 最短局部片段：带条件的资源（条件 `CreateTemplate` 已在 `Conditions` 中声明，`TemplateName` 为已声明参数；`AgentTemplate`、`AgentTemplateId` 等名称仅示意结构，实际使用调用方为本次部署绑定的逻辑 ID 与参数名）：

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

## 输入绑定与参数元数据

- 调用方要求执行时必须提供且无默认值的外部输入时省略 `Default`；`Required` 只影响控制台前端显示，不参与校验，除非调用方明确要求控制台必填提示，否则不要写入（[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数元数据只写调用方明确指定的键和值：未指定时参数定义只保留 `Type` 与调用方要求的键（例如 `NoEcho`、明确指定的 `AllowedValues`），不添加 `Description`、`Label` 等可选元数据（[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 资源 schema 的属性描述只用于理解字段含义，不是参数元数据来源；凭既有知识概括的字段说明同样不能补写成参数 `Description`。

## 结果引用边界

- 已核实的 `Fn::GetAtt` 输出属性仅 `TemplateArn`、`TemplateId`、`TemplateName`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)），引用该资源的输出限于这三者。
- 该资源 `Ref` 的返回值未经官方摘要确认：需要时查询官方 schema，不得假设 `Ref` 等价于某个 `Fn::GetAtt` 属性。
- 输出属性 `TemplateName` 与输入属性 `Properties.TemplateName` 同名但位置不同：前者用 `Fn::GetAtt` 获取，后者在 `Properties` 中声明，核对时不要混淆。
- 调用方只指定输出逻辑 ID 与返回属性时，`Outputs` 中除按条件规则需要的 `Condition` 外只保留 `Value`；`Description`、`Label` 等均为可选元数据，除非调用方明确要求，不要添加（[官方 Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
