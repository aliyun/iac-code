# AppFlow

计算巢 AppFlow 是阿里云的应用集成与自动化工具：连接器（Connector）连接不同系统与应用，包含鉴权设置、触发器与执行动作；连接流（Flow）把多个连接器的触发事件与执行动作编排在一起，实现跨系统的业务流程自动化；凭据管理（AuthConfig，即用户授权配置）加密存储访问外部系统所需的认证信息（如用户名、密码、API 密钥）并控制访问，供连接流在运行时安全使用（[产品概述](https://help.aliyun.com/zh/compute-nest/appflow/)）。本页是用 ROS 原生模板编排 AppFlow 的产品入口：先分清「建流程、建凭证、查凭证」三类操作，再选资源与字段。

## 资源选型

- **创建或更新连接流** → `ALIYUN::AppFlow::Flow`（写入型资源）。纯新建时仅 `FlowName` 必填；更新已有流程或创建新流程版本必须另给输入属性 `FlowId` 指定目标流程。创建后用 `Fn::GetAtt` 取输出 `FlowId`、`WebhookAddress`。新建与更新的区分、流程内容来源、启停控制与哪些属性允许更新，见[创建与更新连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)。栈更新后流程未按预期启用/停用、参数变化未生效、误改不允许更新的属性期待原地生效，或出现参数类型与引用绑定报错时，按症状定位所改属性再判断处置，见[排查栈更新后连接流未生效与启停问题](knowledge://clouds/aliyun/products/appflow/flow-update-troubleshoot.md)。
- **新建用户授权配置** → `ALIYUN::AppFlow::UserAuthConfig`（写入型资源）。在调用方已有的连接器下创建一份凭据，`AuthConfig`、`AuthConfigName`、`ConnectorId` 三项全部必填；依赖连接器已存在，且 `ConnectorId` 创建后不允许更新，连接器归属应在创建期定好。凭据 ID 经输出 `AuthConfigId` 获取。见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/auth-config-manage.md)。
- **复用已有授权凭证** → `DATASOURCE::AppFlow::UserAuthConfigs`（只读数据源）。按必填的 `ConnectorId` 查询，可选按名称过滤；有结果的前提是该连接器下已存在授权配置；输出 `AuthConfigIds`、`AuthConfigs`。它只读取，不创建、不修改，不能替代上面的写入资源。选型与栈更新时的刷新策略见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/auth-config-manage.md)。

## 关键约束与操作判断

- 创建凭证与查询凭证是两类操作，不可互相替代；创建 Flow 也不会自动产生授权配置。两类凭证操作都依赖已存在的连接器（`ConnectorId` 由调用方提供）；连接器本身的 ROS 资源类型未在本页核实，需要时查官方 ROS 资源目录。
- **连接流与授权配置没有属性级绑定。** 已核实的 Flow 属性中没有直接引用授权配置 ID 或数据源输出的字段，两者在模板中独立声明，不得虚构绑定。流程使用需要用户授权的连接器时，运行依赖已存在的凭证，这是业务层依赖；把凭证信息写进流程内容属于 Flow 的 `Template` / `Parameters` 内部结构，该结构未核实，写入前必须查官方 schema，边界见[创建与更新连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)。
- **复用已有资源与同栈创建分开决策。** 复用已有凭证用数据源查询并把结果交给下游；需要新凭据用写入资源创建。同栈「先创建、后查询」的顺序、敏感凭证的参数化传入、栈更新时的数据源刷新，见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/auth-config-manage.md)。
- **输出按资源归属取用，同名不同义分方向。** `FlowId` / `WebhookAddress` 属于 Flow，`AuthConfigId` / `AuthConfig` 属于 UserAuthConfig，`AuthConfigIds` / `AuthConfigs` 属于数据源，`Fn::GetAtt` 不得跨资源混用。Flow 的输入 `Properties.FlowId` 与输出 `FlowId`、UserAuthConfig 的输入 `AuthConfig` 与输出 `AuthConfig` 含义不同，逐项区分见对应专题。交付约束明确限定字段范围（仅用要求的字段、不另加元数据）时，输出条目不补齐 `Label` 等惯例键，显式约束优先于通用模板惯例，取舍与回读要点见[创建与更新连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)。
- 条件创建/查询时，资源与引用其输出的 `Outputs` 使用同一 `Condition`；条件不满足时数据源不执行查询，依赖其输出的下游资源或输出也应置于一致的条件之下。通用条件写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 导航与查询入口

- 生成或修改模板前先读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、`Ref` / `Fn::GetAtt`、`DependsOn`、Outputs 规范），本页与专题不重复通用函数说明；产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)。
- 字段核实顺序：本页与专题结论 → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` → `aliyun_doc_search(keywords="<资源类型或属性>", category_id=28850)` → 各专题链接的官方资源文档。本页与专题已给出核实结论的字段直接使用，不再发起额外查询；只有标注未核实的字段或摘录缺失的细节才逐级核实，仍无法确认时如实说明，不虚构枚举、长度限制或嵌套结构，不凭字段名或 API/SDK 参数名推断 ROS 层级。
- 工具边界：`aliyun_api_doc` 只查询 API 本身的元数据/文档（product+action+version，如 `ros` / `GetResourceType` / `2019-09-10`），不能执行业务调用，也不会返回某个资源类型的属性 schema——给它传 `action="GetResourceType"` 拿不到 `ALIYUN::AppFlow::*` 的属性表，不要用它替代资源 schema 查询。`GetResourceType`、`ValidateTemplate` 的实际调用需要 `aliyun_api`，`ValidateTemplate` 的 `TemplateURL` 支持当前工作目录内的本地文件路径。环境未暴露 `aliyun_api` 时，直接以本页/专题与官方文档为据完成离线校验，不要再绕道 `aliyun_api_doc` 试探，并在交付说明中如实注明，不得宣称已通过在线模板校验。模板校验通过不代表资源库存、账号权限、部署结果或运行时健康已验证。
- 查询重试：API 元数据或文档查询报「暂时不可用」属临时故障，短暂等待后原样重试同一调用一次；仍失败则如实报告临时失败，不得据此断言 API 或资源类型不受支持，也不改写已核实的结论。所需字段若已被本页与专题的核实结论覆盖，直接按其交付，并注明该细节未能在线复核即可，不必为临时故障阻塞。
