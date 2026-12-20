# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录建多账号组织关系，资源组与标签做单账号分组分账，资源共享把指定资源共享给成员，资源中心跨账号、产品、地域搜索（[产品概览](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)）。云端存在性、权限与部署结果以实际调用和栈事件为准。

## 核心选型

- `ALIYUN::ResourceManager::ResourceDirectory`：开通资源目录，是账号级治理动作而非只读查询；仅治理环境确需多账号组织关系与集中管控时声明，单账号分组选资源组。开通前判定、官方属性与输出语义、条件排查见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)。
- `ALIYUN::ResourceManager::DelegatedAdministrator`：把资源目录成员登记为可信服务的委派管理员；既有不变复用，确需新增且由栈管理才声明，换成员或换服务按新目标组合分流。见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)、[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)、[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)；仅治理环境条件登记、其余环境跳过时，先定组织级登记归属并逐项处置三项输出引用，见[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「委派管理员的条件启用与引用处置」。
- `ALIYUN::ResourceManager::ControlPolicy`：创建自定义管控策略；栈内新建才声明，栈外已生效策略复用已核实 `PolicyId`。见[创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)、[条件排障](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)（按环境启用时）、[既有策略归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)（纳管或改配置前）。
- `ALIYUN::ResourceManager::ControlPolicyAttachment`：把已核实策略绑定到 Root 节点、资源夹或成员账号；创建或复用策略不等于绑定。绑定标识、必填与不可更新边界、漏绑错绑与预期跳过见[按条件绑定管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)。
- `ALIYUN::ResourceManager::Role`：确需可被受信主体扮演的身份才声明；单账号分组分账走资源组，跨账号直接用指定资源走资源共享，多账号组织关系走资源目录；不是 `ALIYUN::RAM::Role`，创建/更新/迁移不等于授权完成。见[创建角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)、[角色选型](knowledge://clouds/aliyun/products/resourcemanager/role-selection-by-condition.md)、[授权核对](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)、[更新角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)、[迁移角色](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。
- `ALIYUN::ResourceManager::SavedQuery`：创建自定义查询模板以沉淀查询表达式，创建模板不等于执行搜索；必填与命名、输入参数契约、条件启用与被跳过引用处置见[配置约束与条件启用](knowledge://clouds/aliyun/products/resourcemanager/saved-query-configuration.md)。
- `DATASOURCE::ResourceManager::ResourceGroup`：只读查询已存在资源组，不创建、修改、删除或迁移；只需组 ID 时用专用输入参数，不为取 ID 启用查询，同栈新建另选创建类资源。见[查询资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)、[刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)、[条件启用与引用处置](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。条件为真而栈表现异常时，按栈事件与条件实际取值区分未执行、执行失败、已执行但值异常三态，执行失败不是预期跳过，分诊见该条件专题「条件启用资源组查询的故障分诊」。

## 关键约束

- 原生 ROS 模板（JSON/YAML）的 `ROSTemplateFormatVersion` 是必选头部字段，当前版本号 `2015-09-01`；不凭印象另写版本号，也不因调用方限制资源级条件、依赖、元数据或策略而省略该头部（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。
- 标识各属其资源、不互换，语义见对应专题；创建资源与只读数据源的返回属性不可互用。官方摘录未给出固有栈依赖，组合部署按各自定义核对。
- 不为消错删条件、强行创建或挪用另一资源的输入；调用方指定的专用输入优先，同一属性不重复设参，控制开关只供条件比较。

## 查阅与复核

- 按类型与业务动作只读对应专题，不顺序通读，不跨类型连带读。
- 专题已给字段、参数类型、输出与边界时直接据此作答，官方链接只用于溯源，不为确认同一事实另发文档搜索；仅字段缺失、结论冲突或需完整枚举时才查官方定义或 ROS `GetResourceType`。抓取失败不重复同一失败请求，也不跨产品全局检索同名属性补证；证据缺失不推断产品不支持，标「未核实」并保守处置。
