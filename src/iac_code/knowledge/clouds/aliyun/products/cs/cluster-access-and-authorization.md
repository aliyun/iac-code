# 授权与获取集群访问凭证

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::GrantPermissions` 与 `DATASOURCE::CS::ClusterUserKubeconfig` 的操作判断；完整属性和权限含义按各自官方资源文档核对。

## 何时授权 RAM 用户

需要为 RAM 用户追加某个 ACK 集群或命名空间的访问权限时，使用 `ALIYUN::CS::GrantPermissions`。它只声明授权，不创建、修改或删除集群；在既有集群模板上应用时应保持既有集群资源不变，只新增授权所需对象。

- 本资源必填 `Permissions`（List，官方约束长度 0~20）与 `UserId`（String）。`UserId` 是被授权主体 ID，不要虚构。官方中文页与英文元数据对主体是 RAM 用户还是 RAM 角色存在措辞差异；涉及 RAM 角色授权时先按目标 schema 核实。
- 权限列表每项至少包含 `ClusterId`、`RoleName`、`RoleType`；这些字段位于列表项内部，不上提到资源 `Properties` 顶层。`ClusterId` 在 `RoleType` 为 `all-clusters` 时可为空字符串。
- `RoleName` 的常见示例包括预置角色 `admin`、`ops`、`dev`、`restricted` 或自定义 ClusterRole 名称；`RoleType` 常见示例为 `cluster`、`namespace`、`all-clusters`。完整枚举与条件以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)为准。
- 授权列表项的 `ClusterId` 可指向既有集群参数，或引用同模板集群资源及其 `ClusterId`。引用即形成依赖；集群 ID 来自模板外既有资源时，不为其写 `DependsOn`。`IsCustom`、`IsRamRole`、`Namespace` 等可选字段仅在对应授权条件需要时写入。
- 权限列表整体由调用方经参数传入时，`Permissions` 直接引用参数；需要让列表项引用同模板集群资源时才使用内联列表，模板函数写在资源属性中而不是参数取值中。
- 本类型官方 `Fn::GetAtt` 返回值为无。不要臆造 `PermissionId` 等返回属性，也不要套用集群资源返回列表；需要输出时用 `Ref` 引用资源本身。授权是否生效取决于真实账号与权限，模板生成阶段不能宣称已验证。

## 何时获取 kubeconfig

需要输出或传递集群访问凭证时，使用 `DATASOURCE::CS::ClusterUserKubeconfig`。它按 `ClusterId` 查询 kubeconfig，不修改集群。返回 `ClusterId`、`Config`、`Expiration`；`Config` 是完整凭证内容，`Expiration` 为 RFC 3339 UTC 时间。

- `PrivateIpAddress` 为 `true` 时取内网 kubeconfig，为 `false` 时取公网 kubeconfig。选择公网凭证前确认集群已开放 API Server 公网端点；内网访问场景应选择内网凭证。该开关与集群的 SNAT 出公网能力不是同一件事。
- `TemporaryDurationMinutes` 控制临时凭证有效期，官方标注 15~4320 分钟；不指定时由系统确定，实际过期时间以 `Expiration` 为准。
- `RefreshOptions` 常见示例为 `Never`、`Always`，仅在明确要求时写入。
- `ClusterId` 可引用既有集群参数、同模板集群资源或其 `ClusterId` 返回值；直接引用即形成依赖，未直接引用时才显式 `DependsOn`。
- kubeconfig 属于敏感凭证。写入资源栈输出会扩大暴露面，只在明确需要时输出，并控制日志、展示与下游共享范围。生成模板不代表已经取得凭证；凭证可用性还取决于集群状态、访问路径和账号权限。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions
- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig
- https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-clusteruserkubeconfig
