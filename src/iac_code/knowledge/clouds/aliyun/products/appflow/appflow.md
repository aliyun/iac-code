# AppFlow 连接流

计算巢 AppFlow 是阿里云计算巢平台上的应用集成与流程自动化工具：连接器（Connector）打通不同系统与应用，连接流（Flow）把连接器的触发器（Trigger）事件与执行动作（Action）编排成自动化业务流程，无需深入编程；访问外部系统所需的认证信息（用户名、密码、API 密钥等）由凭据管理（AuthConfig，即用户授权配置）统一保存和保护（[产品概述](https://help.aliyun.com/zh/compute-nest/appflow/)）。

ROS 原生模板中本页覆盖两个已核实类型：

- `ALIYUN::AppFlow::Flow`：创建或更新连接流（写入型资源），输出 `FlowId`、`WebhookAddress`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)）。
- `DATASOURCE::AppFlow::UserAuthConfigs`：按连接器查询已有用户授权配置（只读数据源），输出 `AuthConfigIds`、`AuthConfigs`（[数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)）。

其他 AppFlow 资源类型或本页未覆盖的字段，使用前查 ROS 资源目录与对应 schema；本页结论不外推为整个产品的限制，也不代表账号权限、资源库存或部署结果已验证。

## 先选路径

| 业务目标 | 选择 | 决定性判断 |
| --- | --- | --- |
| 新的集成场景 | 同栈新建 Flow | `FlowName` 是新建时唯一必填属性，流程内容由 `Template` 或 `TemplateId` 决定 |
| 改已有流程或发布新版本 | 更新 Flow | 必须显式给出输入属性 `Properties.FlowId` 指定目标流程，可更新字段有限 |
| 流程要调用需鉴权的连接器 | 先备齐凭证 | 这两个 ROS 类型都不创建凭证，数据源只能查已有凭证 |
| 只需把已有凭证交给下游 | 只声明数据源 | 不必同时创建 Flow，两者没有属性级强制依赖 |
| 按环境决定是否创建或查询 | 条件化声明 | 用 `Conditions` + `Fn::Equals` 控制，资源与引用其输出的输出项置于同一条件 |

新建与更新的字段差异、启用与启动的区别见[创建、更新与启用连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)；凭证前提、名称过滤、刷新策略与条件化查询见[查询与复用连接器授权凭证](knowledge://clouds/aliyun/products/appflow/auth-config-reuse.md)。

## 跨场景约束

- 两个资源在模板中独立声明，没有属性级强制依赖；Flow 的已核实属性中没有引用凭证 ID 的字段，不得虚构 Flow 对 `AuthConfigIds` 的属性绑定。
- 业务依赖是条件性的：流程使用需鉴权的连接器时，运行依赖已存在的授权配置。把授权信息写进流程内容属于 `Template` / `Parameters` 的内部结构，官方 ROS 文档未给出映射，未核实前不写，也不得凭 API/SDK 字段名推断 ROS 层级。
- 更新窗口很窄：改名、换流程模板内容、改启动开关都不能指望栈更新原地生效；数据源换连接器或换名称过滤等于换查询目标。设计变更前先确认 ROS 的更新行为，可更新字段清单见两篇资源专题。
- 数据源只读，不创建也不修改凭证；查询有结果的前提是目标连接器下已存在凭证，创建 Flow 也不会自动产生凭证。
- 输出归属固定：`FlowId`、`WebhookAddress` 只能从 Flow 取，`AuthConfigIds`、`AuthConfigs` 只能从数据源取，`Fn::GetAtt` 不得跨资源混用。
- 只写用户要求、必填或条件必填的属性，不主动补齐可选属性或默认值；用户明确指定的命名、取值与表达式写法逐字保留。

## 查询与工具顺序

1. 本入口选路径，再到对应专题看具体配置决策。
2. `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 核实必填、允许更新、约束与返回值。
3. `aliyun_doc_search(keywords="<资源类型或属性>", category_id=28850)` 补操作前提与控制台侧步骤。
4. 仍不确定就读上面两条官方资源文档；确认不了的写进交付说明，不臆造取值、长度或结构。

`aliyun_api_doc` 只查 API 元数据（product/action/version，如 `ros`/`GetResourceType`/`2019-09-10`），不能执行业务调用；`GetResourceType` 与 `ValidateTemplate` 要靠 `aliyun_api`。环境未暴露 `aliyun_api` 时只能离线核对，并如实注明未做在线校验。

通用条件部署、函数与 Outputs 规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)。产品相关核对点、瞬时失败重试与未核实项见[核对模板与处理查询失败](knowledge://clouds/aliyun/products/appflow/template-check-retry.md)。
