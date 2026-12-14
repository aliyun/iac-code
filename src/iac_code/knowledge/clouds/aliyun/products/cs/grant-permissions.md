# 为 RAM 用户授予集群访问权限（ALIYUN::CS::GrantPermissions）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

该资源为指定 RAM 用户（子账号）授予 ACK 集群访问权限，按预置角色或自定义 ClusterRole 授权，只做授权声明，不创建、修改或删除集群。典型场景是模板中已有新建集群（或既有集群 ID 经参数传入），需要为子账号追加权限：以最小变更新增本资源及用户明确要求的参数与输出，既有集群等资源的字段、取值、逻辑 ID 与引用关系一律保持不变，也不因本资源的约束删改其他非目标资源。

## 两个必填输入

- `UserId`（String，必填、允许更新）：被授权 RAM 用户（子账号）的 ID，可 `Ref` 已声明参数或按用户给定值写入，不得猜测或虚构账号 ID。文档措辞存在差异：官方中文页描述为「RAM 角色的 ID」，离线属性摘要描述为 The ID of the RAM user；是否按 RAM 角色授权由列表项 `IsRamRole` 控制，涉及 RAM 角色授权时按目标官方 schema 核实后再写入。
- `Permissions`（List，必填、允许更新）：授权列表，离线属性摘要（`ROS/GetResourceType`）标注长度 0~20。整体写法二选一：要么整体 `Ref` 一个 `Json` 参数，要么在模板内写内联列表，不替调用方展开或补值。

## 授权范围怎么定

每条授权是 `Permissions` 的列表元素，必填 `ClusterId`、`RoleName`、`RoleType`，这些字段属元素内部，不得上提到资源 `Properties` 顶层，也不得凭字段名或 API/SDK 参数推断层级。

- `RoleType` 决定授权维度：`cluster`（集群维度）/ `namespace`（命名空间维度）/ `all-clusters`（所有集群维度）。`all-clusters` 时 `ClusterId` 传空字符串；`namespace` 维度的命名空间取值等条件约束以目标官方 schema 为准，`Namespace` 在集群维度授权时默认为空。
- `RoleName` 取预置角色 `admin`（管理员）/ `ops`（运维人员）/ `dev`（开发人员）/ `restricted`（受限用户），或自定义的 ClusterRole 名称；自定义授权用 `IsCustom=true` 标记，`IsRamRole` 标记是否为 RAM 角色授权。两个开关可选，仅在用户要求或条件满足时写入，不主动补默认值。

## 集群 ID 的来源决定写法

- 调用方在参数取值中直接给出集群 ID（既有集群或调用方已知 ID）时，`Permissions` 整体经 `Json` 参数 `Ref` 传入，模板只写 `{"Ref": "<参数名>"}`，列表内容由调用方提供并核对。
- 需要让列表项 `ClusterId` 引用同模板已声明的集群资源时，把该列表项写在 `Properties.Permissions` 的内联列表中，使 `Ref` / `Fn::GetAtt` 出现在模板正文里；模板函数写在资源属性中，参数取值不是书写模板函数的位置。引用即形成隐式依赖，无需再写 `DependsOn`；集群 ID 经参数传入时 `Ref` 参数，不为既有集群声明创建资源，也不对模板外资源写 `DependsOn`。
- 内联列表项的最短局部片段（占位符）：

```json
{"ClusterId": {"Ref": "<集群资源逻辑ID>"}, "RoleName": "<预置角色名或自定义 ClusterRole 名>", "RoleType": "<授权类型>"}
```

## 输出与校验边界

- 官方文档本类型的返回值 `Fn::GetAtt` 为「无」，即没有可用的返回属性。不得按其他 CS 资源的惯例臆造 `ClusterId`、`PermissionId` 之类属性名，也不得套用 `ASKCluster`、`ManagedKubernetesCluster` 的返回列表。需要输出时用 `{"Ref": "<本资源逻辑ID>"}` 引用资源本身；确需其他返回属性时先查本类型官方 schema 或 `ROS/GetResourceType`。
- 模板生成与离线校验只证明结构与引用关系正确，不代表云端授权已生效；RAM 用户是否存在、授权内容是否合法、操作账号是否具备授权权限，需在部署前结合真实环境确认。

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions
