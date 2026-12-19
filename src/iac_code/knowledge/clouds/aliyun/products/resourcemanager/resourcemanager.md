# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录用于建立全局一致的多账号、多级资源（账号）组织关系；资源组与标签用于单账号内分层管理资源；资源共享用于成员间共享；资源中心用于跨账号、跨产品、跨地域搜索。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[产品指南](https://help.aliyun.com/zh/resource-management/)。本入口面向 ROS 模板的类型选型、条件与引用核对；云端存在性、权限和部署结果仍需另行验证。

## 核心选型

- 开通资源目录：`ALIYUN::ResourceManager::ResourceDirectory`，适用于企业治理环境确需建立多账号组织关系。官方属性定义为无；开通后系统创建 Root 资源夹并把当前账号设为企业管理账号。仅需单账号资源分组时选资源组，不能把开通声明当作创建业务资源夹或查询既有目录。条件启用、空属性边界与跳过输出处置见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)。
- 登记委派管理员：`ALIYUN::ResourceManager::DelegatedAdministrator`，用于把资源目录中的成员账号登记为可信服务的委派管理员；仅栈内新增登记时声明，复用栈外既有委派不声明本资源。迁移分流与既有委派保护见[委派管理员配置迁移与既有委派保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)。
- 新建自定义管控策略：`ALIYUN::ResourceManager::ControlPolicy`，适用于栈内创建并管理自定义管控策略。仅复用既有策略时不声明本资源，由调用方提供已核实的 `PolicyId`。字段、参数与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，条件排障见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)。
- 新建资源管理角色：`ALIYUN::ResourceManager::Role`，只有确需可被受信主体扮演的身份时才在该条件分支声明；单账号分组与按组分账走资源组，跨账号直接使用指定资源走资源共享（允许操作因资源类型而异），多账号组织关系与集中管控走资源目录，角色不产生分组、分账、共享或目录组织效果，条件分支的诉求分流见[按条件判断诉求是否需要资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/role-selection-by-condition.md)。此类型不是 `ALIYUN::RAM::Role`；仅复用已有角色时由调用方传入专用标识。属性、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)，分环境启用与跳过引用处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)，授权就绪核对见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)，栈外存量角色迁入栈管理的分流与保护顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)。
- 查询已有资源组元数据：`DATASOURCE::ResourceManager::ResourceGroup`，只读查询已存在资源组，不创建、修改、删除或迁移资源；属性全部可选。只传已有组 ID 时用专用输入参数，不为取 ID 启用查询；同栈新建另选创建类资源。
  - 三层判断互不替代：条件启用决定本环境是否执行查询；`IncludeTags`（默认 `false`）决定结果是否含标签；`RefreshOptions`（默认 `Never`）决定栈更新是否重新查询。条件为真或发生栈更新都不保证取到最新元数据，下游需最新状态、地域状态或标签时才显式 `Always`，标签开关不替代刷新。
  - 字段、输出与存量切换见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)；分环境启用或需最新元数据时读[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「资源组查询启用后的刷新决策」，按启用/跳过分支核对取值、默认行为与元数据引用处置；仅需查询时点结果且无条件时不必读该专题。官方依据见[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。
- 官方摘录未给出这些资源间的固有依赖；组合部署按各自定义核对，不臆造前置关系或输入互换：`PolicyId` 只属管控策略，`RoleId`/`Arn` 只属角色，资源组 ID 与组元数据只属资源组查询，目录开通输出只属 `ResourceDirectory`，`AccountId`/`ServicePrincipal` 只属委派管理员。

## 关键约束与排查

- 条件启用先核对环境参数取值、比较字面量、条件名与启用语义；调用方点名的资源逻辑 ID、参数名、输出名与引用表达式逐字保留，类型短名只用于 `Type`。预期跳过时扫描全模板对该资源的 `Ref`/`Fn::GetAtt` 引用，逐项同条件跳过或改用调用方提供的已核实标识，不删条件、不强行创建、不挪用其他资源输入。资源目录、管控策略、角色与资源组查询的分支细则分别见对应专题。
- 输入与输出按各自 schema 核对：调用方明确指定的专用输入优先于派生命名，同一属性不另设重复参数；控制开关只供条件比较，不绑业务属性。委派管理员 `AccountId` 与 `ServicePrincipal` 语义不同，不得同值互抄；角色与资源组查询的输入、输出不可互用，详见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)与[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 新建或复用角色都不等于授权完成：标识可引用、扮演策略已填或资源组 ID 已传入都不证明下游操作权限。宣称前按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支列出受信主体、操作、范围、授权来源与核实状态。
- 已部署栈改角色属性前先核对可更新性与旧 `Arn`/`RoleId` 引用处置，不可更新属性的实际替换或拒绝行为未证实时先查官方定义，见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)。
- 栈外存量角色迁入栈管理前先分流：只引用走复用输入，确需栈管生命周期才迁移；同名声明是接管还是冲突未核实，先经官方定义或 ROS `GetResourceType` 核实，未证实前不删旧腾名，新建、授权核对、引用切换与退役顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。

## 查阅顺序

- 属性、条件、输出与排障细节按选型旁链接按需读取专题，避免全量读取。
- 专题已核对并链接官方定义的结论可直接采用，冲突以官方为准；未核实或未覆盖处查官方定义或 ROS `GetResourceType`，暂时不可用时稍候重试一次，仍失败换用另一入口并保持「未核实」，不当作 API 不支持。参数写法查[ROS 模板结构官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)，条件写法查[ROS 条件官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
