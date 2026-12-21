# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录建多账号组织关系，资源组与标签做单账号分组分账，资源共享把指定资源共享给成员，资源中心跨账号、产品、地域搜索（[产品概览](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)）。云端存在性、权限与部署结果以实际调用和栈事件为准。

## 核心选型

- `ALIYUN::ResourceManager::ResourceDirectory`：开通资源目录，是账号级治理动作而非只读查询；仅治理环境确需多账号组织关系与集中管控时声明，单账号分组选资源组。开通前判定、属性与输出语义、条件排查见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)。
- `ALIYUN::ResourceManager::ResourceGroup`：在单个阿里云账号内新建并管理资源组，用于多地域、多种云资源的集中分组、分组授权与按组查看账单；多账号组织关系走资源目录，跨账号共享指定资源走资源共享。已有组优先复用调用方已核实组 ID，只查元数据用数据源。组 ID、唯一标识与显示名不可互换；必填即 `DisplayName` 与 `Name`，前者可更新、后者不可更新；改显示名或换唯一标识前，先固定旧组基线与全模板引用，换标识不预设栈行为并保护旧组。约束与引用切换见[资源组改配的标识与引用保护](knowledge://clouds/aliyun/products/resourcemanager/resource-group-reconfiguration.md)。
- `ALIYUN::ResourceManager::DelegatedAdministrator`：把资源目录成员登记为可信服务的委派管理员；既有不变复用，确需新增且由栈管理才声明，换成员或服务按新目标组合分流。字段、迁移与能力见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)、[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)、[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)；条件登记与跳过时的组织级归属及三项输出处置见[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「委派管理员的条件启用与引用处置」。
- `ALIYUN::ResourceManager::ControlPolicy`：创建自定义管控策略；栈内新建才声明，栈外已生效策略复用已核实 `PolicyId`。见[创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)、[条件排障](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)、[既有策略归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)。
- `ALIYUN::ResourceManager::ControlPolicyAttachment`：把已核实策略绑定到 Root 节点、资源夹或成员账号；创建或复用策略不等于绑定。绑定标识、必填与不可更新边界、漏绑错绑与预期跳过见[按条件绑定管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-attachment-conditional.md)。
- `ALIYUN::ResourceManager::Role`：确需可被受信主体扮演的身份才声明；单账号分组分账走资源组，跨账号直接用指定资源走资源共享，多账号组织关系走资源目录；不是 `ALIYUN::RAM::Role`，创建/更新/迁移不等于授权完成。见[创建角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)、[角色选型](knowledge://clouds/aliyun/products/resourcemanager/role-selection-by-condition.md)、[授权核对](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)、[更新角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)、[迁移角色](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。
- `ALIYUN::ResourceManager::SavedQuery`：创建自定义查询模板以沉淀查询表达式，创建模板不等于执行搜索；必填与命名、输入参数契约、条件启用与被跳过引用处置见[配置约束与条件启用](knowledge://clouds/aliyun/products/resourcemanager/saved-query-configuration.md)。
- `DATASOURCE::ResourceManager::ResourceGroup`：只读查询已存在资源组，不创建、修改、删除或迁移；只需组 ID 时用专用输入参数，不为取 ID 启用查询，同栈新建另选创建类资源。常规输入、输出与引用见[查询资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)；仅下游依赖栈更新后的最新元数据时读[刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)；仅条件启用或被跳过引用需处置时读[条件启用与引用处置](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)，条件为真而栈表现异常时按其「条件启用资源组查询的故障分诊」区分未执行、执行失败、已执行但值异常。

## 关键约束

- 原生 ROS 模板（JSON/YAML）的 `ROSTemplateFormatVersion` 是必选头部字段，当前版本号 `2015-09-01`；不凭印象另写版本号，也不因调用方限制资源级条件、依赖、元数据或策略而省略该头部（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。
- 标识各属其资源、不互换，语义见对应专题；创建资源与只读数据源的返回属性不可互用。官方摘录未给出固有栈依赖，组合部署按各自定义核对。
- 不为消错删条件、强行创建或挪用另一资源的输入；调用方指定的专用输入优先，同一属性不重复设参，控制开关只供条件比较。

## 查阅与复核

- 先按入口中对应类型和业务动作选择一个专题；其他专题链接仅在问题匹配该动作时打开，不为同一资源顺序通读，也不跨类型连带读。
- 专题已给字段、参数类型、输出、边界或同义返回属性取舍时直接据此作答，官方链接只用于溯源，不为确认同一事实另发文档搜索。仅字段缺失、结论冲突或需完整枚举时才查同一类型官方定义或 ROS `GetResourceType`；模板函数与参数语法问题查 ROS 模板文档，不用产品 schema 补证。
- 官方查询失败不重复；仅明确提示临时不可用时，可短等待后按同一入口和目标重试一次，仍失败即停用该渠道。证据缺失一律标「未核实」保守处置，不推断产品或 API 不支持，也不跨产品或同名属性补证。
