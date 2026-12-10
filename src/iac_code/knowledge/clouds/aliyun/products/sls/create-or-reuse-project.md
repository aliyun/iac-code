# 创建或复用 SLS 项目

返回[日志服务 SLS 主入口](knowledge://clouds/aliyun/products/sls/sls.md)。本页覆盖项目的新建、复用与只读查询三种操作的配置判断与易错边界；日志库与索引配置见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)。

## 何时新建、复用或查询

- 新建：项目不存在、需要 ROS 管理其生命周期（创建、变更、删除）时，使用 `ALIYUN::SLS::Project`，后续可在同栈创建日志库、索引。
- 复用：项目已由其他栈或控制台创建，本栈只在其下新增日志库、索引。项目名经字符串参数用 `Ref` 绑定下游 `ProjectName`，不在本栈重复创建同名 Project，也不硬编码业务名称。
- 只读查询：需要把既有项目的资源组、地域、状态、配额等属性用于输出或下游决策时，使用 `DATASOURCE::SLS::Project`。它不创建、不修改资源，也不能用来“确保项目存在”；编写前经控制台或 API 确认目标项目存在。

## 新建项目的配置判断

资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project#concept-2325580)。

- 必填 `Properties.Name`。命名仅支持小写字母、数字、连字符（`-`），须以小写字母或数字开头和结尾。离线摘录另给出长度 3–63 的约束，但摘录不完整、字符集正则与文字描述存在出入，完整命名校验以官方资源定义为准；名称唯一性属运行时事实，离线无法验证。
- 容灾冗余：`DataRedundancyType` 可选，官方资源定义给出的 `AllowedValues` 为 `LRS`、`ZRS`，用户指定冗余类型时显式写入。`LRS` 为本地冗余存储；摘录中 `ZRS` 的描述与 `LRS` 重复（疑为笔误），`ZRS` 的含义与地域支持以官方文档为准，有更高容灾要求时先确认目标地域支持情况。
- 描述：`Description` 可选，最长 64 字符，不支持 `<`、`>`、`'`、`"`、`\` 字符。
- 资源组：`ResourceGroupId` 可选，不指定时项目归属默认资源组；需要按资源组分账或授权时显式指定。
- 标签：`Tags` 可选，创建时最多 20 个，每项含 `Key`、`Value`；摘录不完整，完整字段约束见官方资源定义。
- 返回属性：官方仅公布 `Name`，可被 `Fn::GetAtt` 引用，也是同栈日志库、索引的 `ProjectName` 来源。最短局部示例（占位符）：

  ```json
  { "ProjectName": { "Fn::GetAtt": ["<项目资源逻辑ID>", "Name"] } }
  ```

- 其他属性与其他部署模式的条件必选项，依据官方资源定义核对，不凭摘录推断。

## 查询已有项目的配置判断

资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project)。

- 必填 `Properties.ProjectName`（字符串），查询目标须已存在。最短局部示例（占位符）：

  ```json
  { "ProjectName": { "Ref": "<项目名参数>" } }
  ```

- 刷新策略：`RefreshOptions` 可选，官方资源定义给出的 `AllowedValues` 为 `Always`、`Never`，控制栈更新时数据源的刷新策略；`Never` 表示不刷新。需要每次栈更新读取最新属性（如变更后的资源组）时，按官方定义的刷新语义选择 `Always`；摘录描述被截断，完整语义以官方文档为准。
- 公布输出属性：`CreateTime`、`DataRedundancyType`、`Description`、`LastModifyTime`、`Owner`、`ProjectName`、`Quota`、`Region`、`ResourceGroupId`、`Status`。`Fn::GetAtt` 只能取这些属性，不得虚构。例如输出资源组（占位符）：

  ```json
  { "Fn::GetAtt": ["<查询资源逻辑ID>", "ResourceGroupId"] }
  ```

## 模板版本与参数接线

- ROS 原生模板的 `ROSTemplateFormatVersion` 为 `2015-09-01`，模板结构见[官方模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。
- `Ref` 可引用已声明资源、已声明参数或 ROS 支持的伪参数（[官方 Ref 函数](https://help.aliyun.com/zh/ros/user-guide/ref)）；`Fn::GetAtt` 的目标是已声明资源，并且只能读取官方公布的返回属性（[官方 Fn::GetAtt 函数](https://help.aliyun.com/zh/ros/user-guide/fn-getatt)），不得把参数或伪参数当作被取属性的资源。
- 在 SLS 接线场景，已有项目名为外部输入时，用字符串参数加 `Ref` 绑定下游 `ProjectName`，避免硬编码业务名称；参数类型、`AssociationProperty`、约束、默认值按调用方的要求和参数语义设置，不凭空增加无依据的关联类型、约束或默认值。`AssociationProperty` 是参数元数据，避免把自动填某个 `AssociationProperty` 写成 ROS 资源 schema 的强制字段。公共参数规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 易错边界

- 新建资源的项目名字段是 `Name`，数据源与下游资源的项目名字段是 `ProjectName`，两者不可互换。
- `ALIYUN::SLS::Project` 仅公布输出属性 `Name`；资源组、配额、状态等属性只能经 `DATASOURCE::SLS::Project` 查询获得，不要对新建资源虚构 `Fn::GetAtt` 属性。
- 复用已有项目时不要在本栈重复创建同名 Project，会与现有项目冲突或造成重复管理；名称唯一性范围属运行时事实，以官方文档为准。同一项目下重复纳管已有 Logstore、Index 也会与现有资源冲突，应管理对应的现有栈资源。
- 复用前核对项目所在地域与模板/栈地域一致、名称拼写正确、凭证具备相应权限；这些属运行时事实，模板生成与离线校验阶段无法验证，需如实说明。
- 项目改名或跨地域迁移不属于已核对来源覆盖的更新能力，涉及时先查官方文档确认边界与可行路径；若改名需要重建项目，会牵连下游 Logstore、Index 与已写入数据，重建前评估影响。
- 更新已有栈时，请求变更之外的资源与配置均保留，不据此删除既有非目标资源。
- 未确认字段处理：任务必需但资料未覆盖或摘录截断的字段，查询官方 ROS 资源文档/schema；文档或元数据临时不可用（如域名解析失败、元数据暂不可用）不构成资源类型不受支持的证据，应改用已提供的官方字段继续编写并标注未确认项，不凭记忆或 API/SDK 参数推断。
