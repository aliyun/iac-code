# 创建与更新流程（ALIYUN::FNF::Flow）

本页覆盖在栈内声明流程时的命名、定义、角色前置与更新判断；只读取已有流程时改用[查询与复用已有流程](knowledge://clouds/aliyun/products/fnf/flow-query.md)。

## 何时采用

- 需要新建业务流程，或让流程定义随栈版本演进时采用本资源；必填 `Name`、`Definition`。属性均为 String，直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象或列表项。
- 多环境共用一套模板时，可仅在需要独立流程的环境创建本资源，其余环境复用既有流程（见查询专题）；条件开关是 ROS 通用 `Conditions` 机制，条件须先声明再被资源或输出引用。

## 命名与更新（易错边界）

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow#concept-xsc-jmm-4fb)属性表：

- `Name` 长度 1~128 个字符，以英文字母或下划线（_）开头，可包含英文字母、数字、下划线（_）和短划线（-）。
- 唯一性口径两处官方来源不一致：资源文档称名称在「阿里云账号下唯一」，GetResourceType 属性摘要与数据源文档示例称同账号同地域内唯一。设计上按更严格的账号内唯一命名，查询时仍确认目标地域。
- `Name` 不允许更新：更新栈不能改名，改名意味着新建流程；`Definition`、`Description`、`RoleArn` 允许更新，流程定义与角色绑定可随栈演进。
- `ExecutionMode` 与 `ExternalStorageLocation` 不允许更新：执行模式等选型须创建时一次到位，变更需以新 `Name` 新建流程。

## 流程定义 Definition

- 必填，String 类型，遵循 FDL 语法标准；可经 `Ref` 传入承载 FDL 文本的 String 参数。
- [FDL 基本知识文档](https://help.aliyun.com/zh/document_detail/122492.html)给出：流程必含 `version`（仅支持 `v1`）、`type`（取值 `flow`）、`steps`；文档列举的步骤类型有 `task`、`pass`、`choice`、`parallel`、`foreach`、`wait`、`succeed`、`fail` 等（常见列举，完整语法以该文档为准），并提供 `retry`/`catch` 错误处理。常见最小示例（非完整语法）：

```yaml
version: v1
type: flow
steps:
  - type: pass
    name: mypass
```

- 注意：资源文档页示例仍写 `version: v1beta1`，与 FDL 文档「仅支持 v1」不一致，实际取值以 FDL 文档为准。
- 不要把 `Definition` 凭记忆改写为 JSON 对象属性，也不要推断属性摘要未收录的 `Type`、`EnvVars` 等字段；需要确认时查 ROS `GetResourceType`（`ResourceType=ALIYUN::FNF::Flow`）。

## 执行角色 RoleArn（资源依赖）

- 可选。流程执行时由服务扮演该 RAM 角色调用相关服务 API（[数据源文档 RoleArn 输出说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)）。
- 前置条件：角色须已存在，信任策略允许 FnF/云工作流服务扮演，并授予流程所需的调用权限。模板只负责传入 ARN，角色是否存在、授权是否充分不在模板校验范围内，须另行确认；信任策略细节查 FnF 官方文档。
- 仅在流程功能依赖或用户明确要求时填写，不主动补齐。

## 执行模式与其他可选项

- `ExecutionMode`：可选，枚举 `Express`（快速执行模式）、`Standard`（标准执行模式），官方资源文档属性表与 GetResourceType 属性摘要一致。默认值与两种模式的能力差异文档未给出，选型前按[字段查证与模板校验](knowledge://clouds/aliyun/products/fnf/flow-verify.md)查证；设计依赖特定执行模式时显式写入该属性，不依赖服务默认值。
- `ExternalStorageLocation`：可选，流程的外部存储位置。取值格式及与 `ExecutionMode` 的组合约束文档未给出，涉及时查 `GetResourceType`，不推断。
- `Description` 为流程描述；`RequestId` 不指定时系统随机生成，两者一般无需填写，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow#concept-xsc-jmm-4fb)。

## 输出与最小片段

- `Fn::GetAtt` 可用输出：`CreatedTime`、`Id`、`LastModifiedTime`、`Name`（官方资源文档）。流程标识用 `Id`；供同栈数据源按名查询、建立先创建后查询依赖时用 `Name`，见[查询与复用已有流程](knowledge://clouds/aliyun/products/fnf/flow-query.md)。
- 最小 `Properties` 片段（仅必填项，参数名为占位示例）：

```json
"Properties": {
  "Name": { "Ref": "FlowNameParam" },
  "Definition": { "Ref": "FlowDefinitionParam" }
}
```
