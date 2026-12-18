# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录用于全局一致的多账号、多级资源（账号）组织关系，资源组与标签用于分层管理资源，资源共享用于成员间共享，资源中心用于跨账号、跨产品、跨地域搜索。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[产品指南](https://help.aliyun.com/zh/resource-management/)。本入口面向 ROS 模板的类型选型、条件与引用核对；云端存在性、权限和部署结果仍需另行验证。

## 核心选型

- 开通资源目录：`ALIYUN::ResourceManager::ResourceDirectory`，适用于企业治理环境确需建立多账号组织关系。官方属性定义为无；开通后系统创建 Root 资源夹并把当前账号设为企业管理账号。仅需单账号资源分组时选资源组，不能把开通声明当作创建业务资源夹或查询既有目录。条件启用、空属性边界与跳过输出处置见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)。
- 新建自定义管控策略：`ALIYUN::ResourceManager::ControlPolicy`，适用于栈内创建并管理自定义管控策略。仅复用既有策略时不声明本资源，由调用方提供已核实的 `PolicyId`。字段、参数与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，条件排障见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)。
- 新建资源管理角色：`ALIYUN::ResourceManager::Role`，适用于栈内创建并管理可被受信主体扮演的角色；`AssumeRolePolicyDocument` 只定义受信主体，不证明操作权限；仅复用已有角色时由调用方传入专用标识。此类型不是 `ALIYUN::RAM::Role`。属性、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)，授权就绪核对见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)，栈外存量角色迁入栈管理的分流与保护顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)；官方依据见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)。
- 查询已有资源组元数据：`DATASOURCE::ResourceManager::ResourceGroup`，适用于只读查询已存在资源组的元数据；不创建、修改或删除资源组，也不迁移资源。只需把已有组 ID 传给下游时直接用专用输入参数，不为取 ID 启用查询；同栈新建资源组另选创建类资源。字段、输出与存量切换见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)，条件跳过处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)；官方依据见[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。
- 官方摘录未给出这些资源间的固有依赖；组合部署按各自定义核对，不臆造前置关系或输入互换：`PolicyId` 只属管控策略，`RoleId`/`Arn` 只属角色，资源组 ID 与组元数据只属资源组查询，目录开通输出只属 `ResourceDirectory`。

## 关键约束与排查

- 条件启用先核对环境参数取值、比较字面量、条件名与启用语义，开关参数定义只写调用方点名字段；调用方点名的资源逻辑 ID、参数名、输出名与引用表达式逐字保留，类型短名只用于 `Type`。预期跳过时扫描全模板对该资源的 `Ref`/`Fn::GetAtt` 引用，逐项同条件跳过或改用调用方提供的已核实标识，不删条件、不强行创建、不挪用其他资源输入。资源目录、管控策略、角色与资源组查询的分支细则分别见对应专题。
- 新建或复用角色都不等于授权完成：标识可引用、扮演策略已填或资源组 ID 已传入都不证明下游操作权限。宣称前按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支列出受信主体、操作、范围、授权来源与核实状态。
- 已部署栈改角色属性前先核对可更新性与旧 `Arn`/`RoleId` 引用处置，不可更新属性的实际替换或拒绝行为未证实时先查官方定义，见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)。
- 栈外存量角色迁入栈管理前先分流：只引用走复用输入，确需栈管生命周期才迁移；同名声明是接管还是冲突未核实，先经官方定义或 ROS `GetResourceType` 核实，未证实前不删旧腾名，新建、授权核对、引用切换与退役顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。

## 查阅顺序

- 入口已覆盖的选型直接采用；属性、条件、输出或排障细节按需读取对应专题，避免全量读取：
  - 多环境是否开通资源目录、无属性边界、开关参数字段与跳过输出：[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)。
  - 新建或复用自定义管控策略及其条件分支：[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)、[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。
  - 新建或复用角色、条件启用、授权就绪、更新与栈外存量角色纳管：[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)、[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)、[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)、[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)、[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。
  - 只传组 ID、查询组元数据、绑定、刷新与存量切换：[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 本入口与专题摘录的属性、返回值和判断可离线核对；官方链接用于溯源及摘录未覆盖的细节。检索或抓取报网络不可用（如域名解析失败）时停止该渠道，受影响项标「未核实」并保留查询入口，不重复重试同一渠道；其余离线可核对项继续。
- 字段级约束以各资源官方定义或 ROS `GetResourceType` 为准。参数写法查[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)，条件写法查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)；无法确认时标注「未核实，需查询官方 schema」。
