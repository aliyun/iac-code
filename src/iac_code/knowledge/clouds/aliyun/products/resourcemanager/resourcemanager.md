# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录建立多账号组织关系，资源组与标签管理单账号资源分组和分账，资源共享把指定资源共享给成员，资源中心跨账号、产品与地域搜索。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)。云端存在性、权限与部署结果按实际调用和栈事件验证。

## 核心选型

- `ALIYUN::ResourceManager::ResourceDirectory`：仅企业治理环境确需多账号组织关系与集中管控时开通；官方属性为无，开通后系统会创建 Root 资源夹并把当前账号设为企业管理账号；条件为假不等于目录不存在，也不为取输出取消条件或无条件开通，分支判定与下游标识排查见[条件开通](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)，官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcedirectory)。
- `ALIYUN::ResourceManager::DelegatedAdministrator`：把资源目录成员登记为可信服务的委派管理员。既有不变走复用；确需新增且由栈管理才声明；换成员或换可信服务按新目标组合分流。字段与输出见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)；迁移保护见[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)；能力边界见[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)；官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)。
- `ALIYUN::ResourceManager::ControlPolicy`：用于创建自定义管控策略；栈内新建才声明本资源，栈外已生效策略默认复用已核实 `PolicyId`。字段、参数类型与输出见[创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)；调用方要求按环境条件启用时才读[条件排障](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)；栈外既有策略要纳入栈管理或改配置时，先按[既有管控策略纳入模板的归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)分流；官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)。
- `ALIYUN::ResourceManager::ControlPolicyAttachment`：把已核实的自定义管控策略绑定到 Root 节点、资源夹或成员账号；仅创建或复用策略不等于绑定，`AttachmentCount` 不能证明绑定，`TargetId` 与 `PolicyId` 均必填且官方标注不允许更新。按环境绑定、预期跳过与漏绑错绑排查见[按条件绑定管控策略的配置排查](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)；官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicyattachment)。
- `ALIYUN::ResourceManager::Role`：确需可被受信主体扮演的身份时才声明；单账号分组与分账走资源组，跨账号直接使用指定资源走资源共享，多账号组织关系与集中管控走资源目录，角色不是 `ALIYUN::RAM::Role`。字段与条件分流见[创建角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)、[角色选型](knowledge://clouds/aliyun/products/resourcemanager/role-selection-by-condition.md)；授权、更新与迁移见[授权核对](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)、[更新角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)、[迁移角色](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)；官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)。
- `ALIYUN::ResourceManager::SavedQuery`：在指定治理环境创建自定义查询模板以沉淀查询表达式，创建模板不等于执行搜索；必填与命名约束、输入参数契约、条件启用、预期跳过与被跳过引用处置见[自定义查询模板的配置约束与条件启用](knowledge://clouds/aliyun/products/resourcemanager/saved-query-configuration.md)，官方定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-savedquery)。
- `DATASOURCE::ResourceManager::ResourceGroup`：只读查询已存在资源组，不创建、修改、删除或迁移资源；只传已有组 ID 时用专用输入参数，不为取 ID 启用查询，同栈新建另选创建类资源。字段、输出与条件刷新见[查询资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)、[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)；官方定义见[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。
- 专用标识不互换：`PolicyId` 属管控策略，`TargetId` 是策略绑定目标（Root ID、资源夹 ID 或成员账号 UID），`RoleId`/`Arn` 属角色，`SavedQueryId` 与 `SavedQueryName` 属自定义查询模板，资源组 ID 与组元数据属资源组查询，目录开通输出属 `ResourceDirectory`，`AccountId`/`ServicePrincipal` 属委派管理员。官方摘录未给出固有栈依赖，组合部署按各自定义核对。

## 关键约束

- 条件启用、预期跳过与下游引用按[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)核对；不为消错删条件、强行创建或挪用输入。
- 输入与输出按资源 schema 核对：调用方指定的专用输入优先，同一属性不重复设参，控制开关只供条件比较；创建资源与只读数据源的返回属性不可互用。
- 角色创建、更新或迁移不等于授权完成；受信主体、操作、范围、授权来源与旧标识引用见[授权核对](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)。

## 查阅与复核

- 先在入口「核心选型」匹配 ROS 类型与业务动作，再按场景只读直接对应的一页专题：栈内新建读「创建/字段」页，调用方要求按环境条件启用才读「条件」页，条件为假但下游仍需被跳过资源标识时读对应条件专题的引用处置，栈外既有资源读「迁移/归属」页，绑定读绑定页；用条目链接定位，不顺序读取全部专题或为找类型页全库检索。
- 专题已给字段、参数类型、输出与边界时先按专题作答，官方链接用于溯源，不为同一字段重复抓取。仅当字段缺失、结论冲突或需要完整枚举时，再查官方资源定义或 ROS `GetResourceType`；抓取失败不重复同一失败请求，查询失败或摘录缺失按缺证据处理，不推断产品不支持，未核实前保持「未核实」并保守处置。
