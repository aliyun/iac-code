# 日志项目的创建、复用与查询

返回主入口：[日志服务 SLS](knowledge://clouds/aliyun/products/sls/sls.md)。本页覆盖 `ALIYUN::SLS::Project` 与 `DATASOURCE::SLS::Project` 的选择与配置判断。

## 何时新建、复用或只读查询

- **新建**：业务需要独立的日志容器（独立命名、地域、冗余方式或资源组归属）时，栈内声明 `ALIYUN::SLS::Project`，由本栈管理项目生命周期；同栈日志库、索引通过 `Fn::GetAtt` 取其 `Name` 形成隐式依赖。
- **复用**：项目已由其他栈或手工创建、只需在其下新增日志库或索引时，不在本栈重复声明 Project，也不修改或删除项目本身；项目名经参数用 `Ref` 绑定到下游资源的 `ProjectName`。复用前核对项目所在地域与栈地域一致、名称拼写正确、执行身份具备写入权限；这些是运行时事实，模板生成与离线校验无法验证。
- **只读查询**：需要在模板中获取既有项目的地域、状态、配额、资源组等事实（如复用前核对或供输出展示）时，声明 `DATASOURCE::SLS::Project`，它不创建、不修改项目，也不替代下游资源自身的 `ProjectName` 绑定。

## 新建项目的关键配置（ALIYUN::SLS::Project）

以下属性均位于 `Properties` 下，依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project#concept-2325580)：

- `Name`（必填）：官方描述为仅支持小写字母、数字、连字符（`-`），且首尾须为小写字母或数字；schema 约束摘录给出长度 3–63 与 `AllowedPattern` `^[a-zA-Z0-9-]+$`。摘录标注不完整且正则口径宽于文字描述，命名按更严格的小写口径执行，完整约束以官方定义为准。名称还需满足 SLS 唯一性要求，唯一性范围离线资料未给出，使用前查官方文档。
- `DataRedundancyType`（可选）：存储冗余类型，允许值 `LRS`、`ZRS`；`LRS` 为本地冗余存储。摘录中 `ZRS` 的描述与 `LRS` 重复且不完整，其冗余语义与支持地域不据摘录推断，选择前查官方文档。冗余类型影响容灾设计，用户明确指定时应显式写入。
- `Description`（可选）：项目描述，最长 64 字符，不支持 `<` `>` `'` `"` `\` 字符。
- `ResourceGroupId`（可选）：所属资源组；不提供时归入默认资源组。需要按资源组分账或做资源组级授权时显式指定。
- `Tags`（可选）：创建时最多 20 个标签，每个含 `Key`、`Value`；`Key` 的完整约束摘录不完整，使用前查官方 schema。
- 返回属性仅 `Name`，可作 `Fn::GetAtt` 目标；同栈 Logstore、Index 的 `ProjectName` 与模板输出都从这里取值。`ResourceGroupId`、`Region` 等事实要通过 `DATASOURCE::SLS::Project` 查询获取，不得对创建型资源虚构 `Fn::GetAtt` 属性。
- 其他部署模式的条件必填项以官方资源定义为准，使用前逐项核对。

## 项目名怎么绑定到下游资源

- 复用已有项目：下游 `ProjectName` 绑定参数，例如 `"ProjectName": { "Ref": "<ProjectNameParam>" }`。
- 同栈新建项目：下游 `ProjectName` 用 `Fn::GetAtt` 读取项目资源的 `Name` 返回属性，同时形成隐式依赖。最短局部片段（占位符，仅示意同栈引用）：

```json
{ "ProjectName": { "Fn::GetAtt": ["<ProjectLogicalId>", "Name"] } }
```

逻辑 ID 与参数名以当前任务指定为准；参数类型与元数据按用户明确设定配置，见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 只读查询已有项目（DATASOURCE::SLS::Project）

依据[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project)：

- `ProjectName`（必填）：要查询的既有项目名称。数据源本身没有创建能力，项目不存在时无法凭它补建。
- `RefreshOptions`（可选）：栈更新时数据源的刷新策略，允许值 `Always`、`Never`；`Never` 表示栈更新时不刷新数据源。摘录不完整，完整刷新语义与默认值见官方定义，不据此推断默认行为；依赖最新项目事实做判断时，先核对 `Always` 的语义再选用。
- 可用输出属性：`CreateTime`、`DataRedundancyType`、`Description`、`LastModifyTime`、`Owner`、`ProjectName`、`Quota`、`Region`、`ResourceGroupId`、`Status`。`Fn::GetAtt` 只能取这些已公布属性；复用项目前可用 `Region` 核对地域、`Status` 核对项目状态、`Quota` 了解配额。读取项目所属资源组的最短局部片段（占位符）：

```json
{ "Fn::GetAtt": ["<DatasourceLogicalId>", "ResourceGroupId"] }
```

- 数据源查询发生在栈部署或更新时，属运行时行为；离线校验只能核对引用表达式目标合法，不能确认查询结果。

## 易错边界

- 混淆两类类型：需要新建项目时用 `ALIYUN::SLS::Project`；`DATASOURCE::SLS::Project` 仅查询，不能承担创建职责。
- 命名不满足小写、首尾字符或长度约束会导致创建失败；其他未覆盖字段以官方资源定义为准，不凭 API/SDK 参数习惯推断。
- 项目改名或跨地域迁移不属于已核对的更新能力，涉及时先查官方文档确认边界与可行路径，不要假设可以直接更新 `Name`。
- 复用已有项目时重复声明 Project 资源会造成重复创建或冲突；只新增下游资源即可。更新已有栈时保留用户指定的命名与未授权改动的部分；资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
