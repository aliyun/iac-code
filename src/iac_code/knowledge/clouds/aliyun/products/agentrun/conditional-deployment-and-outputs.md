# 条件创建与结果引用

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的按环境选择性创建、逻辑 ID 与引用绑定及创建结果引用；通用条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，可用返回属性见入口「参数类型与返回值」与[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)。

## 何时采用条件创建

- **按环境选择性创建**：为每个环境值声明对应条件（例如用 `Fn::Equals` 比较环境参数与环境值），资源与引用该资源的输出声明相同 `Condition`，避免输出引用未创建的资源。
- **每次都需要创建**：可省略环境参数、`Conditions` 及资源/输出上的 `Condition`，不要为“看起来更完整”添加无用户要求的环境分支。

## 逻辑 ID 与引用绑定

- 资源逻辑 ID 以调用方明确给出的为准；未明写时用其指代该资源的业务名称（类型短名不是逻辑 ID，结论见入口「核心选型」）。`Ref`/`Fn::GetAtt` 的目标必须是同模板中实际声明的参数或 `Resources` 逻辑 ID；资源声明、参数绑定与输出引用一致沿用调用方给定的逻辑 ID，勿改用类型短名或另一资源标识，否则三者整体错位；改动逻辑 ID 时，参数引用与输出引用同步改。输出名由调用方给定，与逻辑 ID 没有派生关系。
- 调用方对返回内容的文字描述用于定位返回属性（对应关系见入口「参数类型与返回值」），描述词不是资源名或逻辑 ID。
- 多资源模板逐个属性核对 `Ref` 指向的是为该资源该属性声明的参数，不要复用另一资源的输入；输出取返回属性用 `Fn::GetAtt`，不得用输入参数或语义未核实的 `Ref` 代替。

## 修改既有条件模板时的保留

- 未被任何资源或输出引用的条件，以及切换属性引用后不再被使用的参数，仍是既有配置的一部分（例如为尚未启用的环境预留的分支）。除非用户明确要求删除，局部修改时一律原样保留，不要因“无引用”而清理。
- 回读以原模板文本为基准，对 `Parameters`、`Conditions`、`Resources`、`Outputs` 逐段对照，确认除请求的改动外零差异；不要只检查改动点，也不要凭印象断言原模板缺少或多出某个条件、参数。数量类断言（参数个数、属性个数等）先从原模板实际清点再写入校验，不要凭预设数量断言，避免误报后返工。
- 更新已部署资源栈时的属性更新决策与资源保护见[配置变更与既有资源保护](knowledge://clouds/aliyun/products/agentrun/configuration-changes-and-protection.md)。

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

- 引用该资源的输出限于入口「参数类型与返回值」列出的三个返回属性。`Ref` 该资源的返回值未经官方确认，需要时按[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)查询官方 schema，不得假设 `Ref` 等价于某个 `Fn::GetAtt` 属性。
- 输出属性 `TemplateName` 与输入属性 `Properties.TemplateName` 同名但位置不同：前者用 `Fn::GetAtt` 获取，后者在 `Properties` 中声明，核对时不要混淆。
