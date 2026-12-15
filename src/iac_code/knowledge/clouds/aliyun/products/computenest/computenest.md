# 计算巢服务（ComputeNest）

计算巢服务实例承载一项服务的部署与运行配置。ROS 中，`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理服务实例，`DATASOURCE::ComputeNest::ServiceInstance` 用于读取已有实例；后者是只读数据源，不创建、修改或接管实例生命周期。先判断目标是交付新实例还是复用已有实例，再选择资源类型。

## 核心选型

- **创建新实例**：使用 `ALIYUN::ComputeNest::ServiceInstance`。`Properties.Service`（map，服务详情）必填，其中 `ServiceId` 必填、`Version` 可选，嵌套结构以目标版本 schema 为准；`Properties.Parameters`（map）按需传入部署参数，键值须匹配目标服务定义。配置、参数绑定与版本差异见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)及[创建资源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)。
- **查询或复用已有实例**：使用 `DATASOURCE::ComputeNest::ServiceInstance`，并提供必填的 `Properties.ServiceInstanceId`（string）。实例可由外部先行创建，也可由同栈创建资源提供 ID。数据源按 ID 查询单个实例，官方属性表没有按服务类型、来源或套餐筛选的输入。拿到 ID 只是前提，不是复用结论：复用前须按只读输出逐项核对适用性，任一关键项不符就改选实例或改用创建资源新建。逐项判据（含代运维「能力」与「是否已开启」的区分）见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)的「复用前适用性核对」，字段定义见[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)。

按任务取页：只读查询、复用判定或读取实例返回属性，读[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)即可；该页已写明数据源自己的必填输入、输出列表与嵌套未知范围，只读任务不要打开[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)，创建侧输入与 `Output`/`Outputs` 快照差异只在需要新建时才相关。新建实例或配置创建侧属性才读创建专题；同栈「创建后查询」两页都读。

## 关键约束与操作判断

- 创建资源的必填服务配置是 `Service`，不是顶层 `ServiceId` 或 `ServiceVersion`；查询资源的必填标识是 `ServiceInstanceId`。不要凭 OpenAPI、SDK 参数名或字段名称推断 ROS 属性层级，也不要混用两类资源的 Properties 与输出。
- 同栈「创建后查询」应以创建资源的 `ServiceInstanceId` 输出作为数据源输入，让引用形成依赖。创建资源的 `Ref` 返回语义未由现有资料确认，不应自行假定它等同于该 ID。
- `Fn::GetAtt` 的第一个元素是已声明资源的逻辑 ID，第二个元素必须属于该资源类型的输出列表。两类资源均列出 `UserId`（用户的 AliUid），它是顶层输出，不在 `Outputs` 嵌套结构内；数据源列出 `Outputs` 但没有 `Output`，创建侧输出列表存在官方快照差异。嵌套输出的内部键须另查 schema，不能臆造；读取指定返回属性用 `Fn::GetAtt`，不用输入参数的值替代资源返回值。
- 调用方明确给出的资源逻辑 ID、参数名与属性引用须原样保留：逻辑 ID 是模板内全部 `Ref`、`Fn::GetAtt` 与条件关联的锚点，需求中给资源命名的表述即逻辑 ID 声明，不是输出概念；改写它会连带参数命名基准与下游引用整体错位。参数命名、绑定与下游引用的逐项核对见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- 条件化创建或查询时，资源和输出的 `Condition` 分别与 `Type`、`Properties` 或 `Value` 同级；条件为假时不执行相应资源操作，输出也不生效，但仍须显式保留必填的 `Properties`，不要借条件省略必需结构。
- 仅配置业务需要、官方要求或调用方明确要求的可选属性，不主动补默认值。文字要求中的模式、版本或规格应映射到经 schema 确认的 ROS 属性并显式配置；无法确认映射时说明未知，不得创造属性。
- ROS 参数名须符合官方字符与唯一性规则。外部输入按资源顶层 `Properties` 键逐项绑定：未单独点名的参数以调用方给定的逻辑 ID 拼接该键原名，类型遵循资源定义（map/list 用 `Json`）；`Service`、`Parameters` 均为 map，默认各整体 `Ref` 一个 `Json` 参数，不默认把 `Service` 拆成嵌套子键名的 `String` 参数（仅调用方显式单独提供该子键时才拆），整体 `Ref` 不豁免 `Service` 的嵌套必填项。绑定单位判定与命名核对见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- 外部输入要求「必填且无默认值」时，由不设置 `Default` 表达，不是添加 `Required: true`：`Required` 仅影响控制台前端的必填显示，不参与参数校验，见[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。调用方限定只用指定字段时，参数与输出都不添加未要求的 `Description`、`Label`、`Required`、`AssociationProperty`、`AssociationPropertyMetadata` 等展示元数据；[通用参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)中「所有参数必须添加 `AssociationProperty`」的建议让位于调用方的字段限定，调用方明确要求时才按其指定的字段与值填写。

## 资料查找顺序

1. 入口与专题已按官方 schema 核对的必填输入、顶层输出名称与含义可直接用于模板，不要为这些已确认字段发起在线抓取或文档检索；执行环境可能无法解析官方域名，此类尝试可能只带来失败与耗时。
2. 只有嵌套子键、取值枚举、条件必选项或版本差异，才查对应官方资源 schema 或目标版本 `GetResourceType`；摘录被截断时不据示例推断完整约束，也不自拟校验白名单。
3. 只有第 2 项的未知内容才需要检索官方资料。在线页不可达（如域名解析失败）时不反复重试，也不改用非官方来源替代；把未确认项保持未知并说明，继续用已确认字段完成模板侧交付。

## 验证边界

静态检查只能确认模板侧结构、类型、引用与部分约束，不证明实例存在、许可在云端有效、代运维已开启或部署健康。云端状态须由具备权限的查询/操作确认；字段约束和版本差异以目标版本官方 schema 为准。

## 通用 ROS 导航

- [ROS 模板结构与最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [参数定义与规则（Json、NoEcho、AssociationProperty）](knowledge://clouds/aliyun/products/ros/template-parameters.md)
