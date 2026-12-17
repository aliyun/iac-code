# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录（多账号组织关系）、资源组与标签（分层管理资源）、资源共享（成员间共享）、资源中心（跨账号/产品/地域搜索）。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[产品指南](https://help.aliyun.com/zh/resource-management/)。本入口面向 ROS 模板编写与离线核对；存在性、权限与可部署性仍需云端验证。

## 核心选型

- 栈内新建自定义管控策略：`ALIYUN::ResourceManager::ControlPolicy`，必填 `ControlPolicyName`、`PolicyDocument`、`EffectScope`；`EffectScope` 官方取值 `RAM` 且不可更新，不能当原地调整；策略标识用 `PolicyId`。仅复用既有策略时不声明本资源，由调用方传入已核实的策略 ID，不挪用角色或资源组标识；属性与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，条件创建排障见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。
- 栈内新建角色并随栈管理生命周期：`ALIYUN::ResourceManager::Role`，必填 `RoleName`、`AssumeRolePolicyDocument`，属性不含资源组字段；只引用已有角色时由调用方传入标识，不声明本资源。本类型即资源管理角色，不是 RAM 角色 `ALIYUN::RAM::Role`；两者属性与返回各按自身官方定义核对，无需跨产品比对。属性类型、参数命名、误绑与输出报错见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)，授权就绪核对见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)。
- 只读查询已有资源组元数据（账号、状态、唯一标识/显示名、标签等）：`DATASOURCE::ResourceManager::ResourceGroup`，经 `Fn::GetAtt` 供 Outputs 或其他资源属性引用；不创建、不修改、不删除资源组，目标组须已存在，改查询目标不等于迁移资源。
  - 只需把已有资源组 ID 交给下游：直接经专用输入参数传入该 ID，不必启用查询；不得换成角色标识。
  - 需要账号 `AccountId`、状态 `Status`、唯一标识 `Name`、显示名 `DisplayName`、标签等组元数据：才声明本数据源，并按需配置 `IncludeTags`、`RefreshOptions`。
  - 同栈新建资源组：本数据源不适用，另选创建类资源并核对官方定义。
  - 只传 ID 与查询元数据的取舍、组 ID 参数命名与绑定、账号 ID 输出核对见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)；刷新策略与存量栈切换目标见同页；条件跳过后的引用处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
- 三者无固有依赖，可独立或组合声明；各资源的输入、输出不可互用（`Arn`、`RoleId` 只属角色，`PolicyId` 只属管控策略，资源组元数据只属资源组查询，`ResourceGroupId` 不是角色或策略标识）。

## 关键约束与排查

- 按条件创建管控策略：先核对环境取值、比较字面量、条件名与启用环境，再分流预期跳过与配置不合规；预期跳过后清查全模板引用并逐项处置；不删条件、不强行创建、不挪用标识，细节见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。
- 条件启用角色或资源组查询两步判断：① 跳过是否预期，非预期先修条件语义；② 预期则逐项决定同条件跳过，或复用调用方传入的既有输入，不留无条件引用。跳过后角色标识需求复用调用方传入的既有角色标识；资源组 ID 需求复用调用方传入的既有组 ID，不必为拿 ID 启用查询；组元数据（账号、状态、标签等）引用须同条件跳过或另核来源。两类复用都不得挪用另一资源的输入或输出。条件语义、全模板引用清单与逐类处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」「下游引用处置」，仅条件部署场景读取。
- 新建或复用角色都不等于授权完成：`AssumeRolePolicyDocument` 只定受信主体，不证明操作权限；只读组查询与传入组 ID 不建立授权。条件成立新建、不成立复用既有角色时，标识可引用、扮演策略已填或组 ID 已传入都推不出下游可操作组内资源。宣称前按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支列出受信主体、下游所需操作、目标资源或资源组范围、授权来源与核实状态；任一项缺证据标「未核实」，两分支不得仅凭标识视为权限等价。模板字段齐备也不等于授权就绪。
- 角色 `RoleName`、`Description` 不允许更新；替换重建会换 `Arn`/`RoleId` 等输出，改前核实处置，见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)，仅已部署栈改属性时读取。

## 查阅顺序

已覆盖的判断直接采用，只读与当前选型或故障对应的专题。本入口与专题已摘录的属性、返回值与判断离线直接采用，不必为已覆盖字段先发起文档检索或抓取；官方链接用于溯源与摘录未覆盖的细节。检索/抓取一旦报网络不可用（如域名解析失败）即停止该渠道，不重试同一 URL/检索，受影响项标「未核实」并保留查询入口，其余可离线核对项继续。

- 纯新建角色：读[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)，该页对参数命名、类型、`NoEcho` 与输出约定已自足。
- 新建或复用自定义管控策略：属性、参数约束与输出读[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)；条件创建、预期跳过与配置错误分流读[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。
- 只传已有组 ID、查询组元数据、组 ID 参数命名与绑定、输入字段最小化与业务场景词边界（含 `Default`/`Required` 等元数据边界）、查询目标绑定与账号 ID 输出核对：读[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 条件跳过后角色或资源组查询的引用处置：读[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
- 新建或复用角色后判断下游操作权限是否就绪：有条件分支时先按[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)确认分支与标识语义，再读[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支取证；角色官方 schema 只核对属性与返回，不用于推断操作权限。
- 已部署栈改角色属性：读[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)。
- 通用参数写法查[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)，条件写法查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)；字段级约束以各资源官方定义或 ROS `GetResourceType` 为准，不凭 RAM API/SDK 字段名推断，无法确认的标注“未核实，需查询官方 schema”。`AssociationProperty`/`AssociationPropertyMetadata` 仅在调用方要求时写入 `Parameters` 下对应参数定义，取值映射再查官方参数文档。
