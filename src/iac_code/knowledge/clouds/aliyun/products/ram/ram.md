# 访问控制 RAM

访问控制 RAM（Resource Access Management）集中管理阿里云账号内的身份与资源访问权限：为人员或程序创建独立身份，再按最小权限授予策略，避免共享主账号导致的权限过高与操作无法追溯。RAM 为免费产品，完成实名认证的阿里云账号可直接使用（[什么是访问控制](https://help.aliyun.com/zh/ram/product-overview/what-is-ram)）。

本页覆盖两个 ROS 类型：`ALIYUN::RAM::Role` 声明供可信实体扮演的角色，`DATASOURCE::RAM::Role` 只读查询账号中已存在的角色。可信实体可以是阿里云账号（跨账号访问）、阿里云服务（服务代操作）或身份提供商（联合身份），角色因此成为跨账号授权与服务联动场景的权限载体。属性完整定义以官方资源文档为准，本页只保留影响选型与配置的判断。

## 核心选型

- 新建角色：账号内没有同名角色，且希望信任策略与权限随栈生命周期统一管理时，用 `ALIYUN::RAM::Role` 创建。
- 复用既有角色：角色由控制台、CLI 或其他系统创建且仍在被业务扮演时，优先用 `DATASOURCE::RAM::Role` 按名称只读引用；必须在模板中声明同名角色时，`IgnoreExisting: true` 只跳过创建、避免命名冲突，并不接管既有角色的信任策略与权限；非 ROS 创建的角色在更新与删除阶段同样被忽略，删栈不会删除它，也不会解绑其策略。接管还是新建、属性更新边界与删除保护见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)。
- 变更已声明角色：先分清允许更新与不允许更新的属性（`RoleName`、`Description`、`IgnoreExisting` 不允许更新），再决定改模板还是新建迁移，判断见上述同一专题。
- 只读查询：数据源不创建、不修改角色，目标角色必须已存在，查询不存在的角色会失败。

## ALIYUN::RAM::Role

创建 RAM 角色，声明“谁能扮演”与“角色能做什么”。

- 依赖：`RoleName` 与 `AssumeRolePolicyDocument` 必填。信任策略是 Map（JSON 对象）而非字符串，可内联或经 `Ref` 引用 `Json` 类型参数传入，参数建议 `NoEcho: true` 脱敏。
- 影响选型的条件：`IgnoreExisting` 为 `false` 时 ROS 执行同名唯一性检查，已存在同名角色则创建报错；`DeletionForce`（删除时是否强制解除关联策略）默认 `false`。两者的完整语义、属性更新边界与删除前检查清单见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)。
- 信任策略结构、权限写法与取值约束（命名长度与字符集、会话时长、标签数量等）见[信任策略、权限与取值约束](knowledge://clouds/aliyun/products/ram/role-trust-and-permissions.md)。
- 输出（`Fn::GetAtt` 可取）：`Arn`、`RoleId`、`RoleName`，可供其他资源引用。
- 官方定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role

## DATASOURCE::RAM::Role

只读查询已存在的角色，把角色信息作为输入提供给模板其他部分。

- 依赖：`RoleName` 可选，官方描述为未指定时使用当前 RAM 角色；查询指定角色必须显式给出名称，且该角色已存在（同栈先创建或账号内已有）。创建资源的必填规则不可套用到数据源。
- 同栈新建后查询必须建立依赖：将数据源 `Properties.RoleName` 设为 `{"Fn::GetAtt": ["<角色逻辑ID>", "RoleName"]}` 形成隐式依赖，或用 `DependsOn` 显式声明，确保先创建后查询；角色在栈外已存在时按名称直接查询。
- 影响选型的条件：`RefreshOptions` 取值 `Always`/`Never`，决定栈更新时是否刷新数据源；角色配置变更后输出是否反映最新值，判断见[既有角色的纳管、配置变更与删除保护](knowledge://clouds/aliyun/products/ram/role-change-and-protection.md)。
- 输出（`Fn::GetAtt` 可取）：`Arn`、`CreateDate`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`，比角色资源多时间与描述类输出；`Fn::GetAtt` 属性名必须属于对应资源类型的输出列表，不得跨类型套用。
- 官方定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role

## 易错边界

- 用途不可互替：`AssumeRolePolicyDocument` 决定谁能扮演角色；`Policies`（List，内联策略内容）与 `PolicyAttachments`（Map，按名称附加系统/自定义策略）决定角色能做什么，类型与用途均不同，不可互相替代。
- 存在性方向相反：创建怕重名，查询要求角色已存在；同栈先创建后查询必须建立依赖。
- 本页未覆盖或存疑的属性、嵌套键与默认值：查官方资源文档，或用 ROS `GetResourceType`（`ResourceType` 传完整类型名）核对 schema；文档检索可用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。不凭字段名或 API/SDK 参数推断 ROS 层级，不把部分取值当完整枚举。
- 离线核对通过不等于部署成功，不据此宣称云端权限或运行时状态已验证。

## 相关页面

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、资源引用与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化与参数元信息（敏感参数 `NoEcho`、`Label`、`ParameterGroups`）。
- RAM 产品文档入口：https://help.aliyun.com/zh/ram/
