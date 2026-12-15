# AppFlow

AppFlow 是计算巢平台上的应用集成与自动化工具：连接器（Connector）连接不同系统与应用，连接流（Flow）把多个连接器的触发事件和执行动作编排成自动化业务流程，凭据管理（AuthConfig）保存访问外部系统所需的认证信息（[产品简介](https://help.aliyun.com/zh/compute-nest/appflow/)）。在 ROS 中，流程与连接器所需的用户授权配置都可以纳入栈管理。本页给出选型、关键约束与导航；具体操作判断见同目录专题。

## 核心选型

- 新建流程、更新已有流程或创建新流程版本：用写入型资源 `ALIYUN::AppFlow::Flow`。必填 `FlowName`；更新或创建新版本时必须另给 `FlowId` 指定目标流程。调用方用某个业务名指代这个 Flow 时，该业务名就是资源逻辑 ID，未单独命名的 `FlowName` 参数按该逻辑 ID 拼接属性原名，输出引用也指向它；不要把类型名 `Flow` 当逻辑 ID。外部系统要通过 Webhook 回调触发栈内连接流时，用返回值 `WebhookAddress` 交付触发地址，不硬编码控制台地址；调用方绑定、属性取舍与地址交付见[创建与更新 AppFlow 流程](knowledge://clouds/aliyun/products/appflow/flow-lifecycle.md)和[连接流 Webhook 触发地址交付](knowledge://clouds/aliyun/products/appflow/flow-webhook-delivery.md)。官方定义：[ALIYUN::AppFlow::Flow](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-flow)。
- 在已有连接器下新建用户授权配置：用写入型资源 `ALIYUN::AppFlow::UserAuthConfig`。`AuthConfig`、`AuthConfigName`、`ConnectorId` 三项全部必填，配置创建在调用方指定的已存在连接器之下；敏感鉴权内容用 `Json` 参数承载，并按调用方要求设置 `NoEcho: true` 避免回显。必填项、可更新字段与易错边界见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/user-auth-config.md)。
- 复用连接器下已有的用户授权配置：用只读数据源 `DATASOURCE::AppFlow::UserAuthConfigs`。必填 `ConnectorId`，只读取、不创建不修改；查询有结果的前提是该连接器下已存在授权配置。栈更新时查询条件 `ConnectorId` / `AuthConfigNames` 不允许原地修改，仅刷新策略 `RefreshOptions` 可调整，且默认 `Never` 不刷新会沿用旧查询结果；「改查询条件」与「刷新查询结果」两类诉求的分岔处理见[新建与复用用户授权配置](knowledge://clouds/aliyun/products/appflow/user-auth-config.md)。
- 授权配置的新建与复用不可互替：数据源不能创建配置，写入资源也不返回已有配置列表；创建 Flow 也不会自动产生授权配置。两类操作的依赖与易错点见上述专题；官方定义：[ALIYUN::AppFlow::UserAuthConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-userauthconfig)、[DATASOURCE::AppFlow::UserAuthConfigs](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)。

## 影响设计的关键约束

- 连接器必须先存在：授权配置的创建与查询都以已存在的 `ConnectorId` 为前提。连接器本身的 ROS 资源类型未在本页核实，需要同栈创建时查官方 ROS 资源目录。
- 流程是否依赖授权配置取决于连接器：AppFlow 连接器默认无需鉴权；选择了鉴权方式的连接器，使用前必须先填写授权信息（[创建连接器](https://help.aliyun.com/zh/compute-nest/create-connector)）。据此决定是否需要授权资源，不给所有流程强加授权配置。
- Flow 与授权配置没有属性级强制依赖：已核实属性中 Flow 不直接引用授权配置 ID 或数据源输出，依赖发生在流程运行期。模板内的先后顺序用属性引用或 `DependsOn` 表达，做法见授权配置专题。
- 未核实的细节不臆造：Flow 的 `Template` / `Parameters`、授权配置的 `AuthConfig` 内部键值结构，以及各资源 `Ref` 的返回值，均未在离线官方资料核实；写入前查对应官方 schema（专题内附链接），不凭字段名或 API/SDK 参数名推断 ROS 层级。

## 关联入口

- 通用 ROS 写法（常用函数、条件部署、Outputs）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)，也可在 `knowledge://` 内检索确认其他页面是否已覆盖目标资源。
