# 无影云手机（CloudPhone）自定义镜像

无影云手机（CloudPhone）基于 ARM 服务器与虚拟化技术提供云上 Android 应用平台，以云端实例形式运行云手机（[产品概述](https://help.aliyun.com/zh/ecp/new-edition/)）。自定义镜像把一台云手机实例的环境固化为可复用的镜像，服务于环境复用、迁移与既有资源栈更新。在 ROS 中，`ALIYUN::CloudPhone::Image` 从实例创建自定义镜像，`DATASOURCE::CloudPhone::Image` 按镜像 ID 只读查询镜像元数据；制作进度（`Progress`）、是否已运行在实例中（`Usage`）、是否已共享给其他用户（`IsSelfShared`）等返回属性可用于切换与清理前的核查。

## 核心选型

- 创建新镜像：用 `ALIYUN::CloudPhone::Image`。必填 `InstanceId` 指向已存在的云手机实例，是唯一创建来源；该资源不接受“来源镜像”输入。
- 复用与查询已有镜像：用 `DATASOURCE::CloudPhone::Image`。必填 `ImageId` 是唯一查询条件，须指向已存在的镜像；只读、按单个镜像查询，官方 schema 未提供按名称、状态等列表过滤的参数，需要列表能力时先查官方 ROS 数据源目录，不要臆造过滤参数。
- 只改镜像名称或描述：在原镜像资源上原地更新，不产生新镜像。更换镜像来源实例：更新原资源无法完成，须保留旧镜像、从新实例另行创建镜像并切换下游引用。既有栈更新与迁移场景（纯创建/查询无需读取）的逐项决策路径、切换前 `Usage` 核查与删除保护见[云手机镜像变更与迁移决策](knowledge://clouds/aliyun/products/cloudphone/image-change-and-migration.md)。
- 两类资源没有必然依赖：数据源的 `ImageId` 是查询输入，不是镜像资源的创建来源；镜像资源的 `InstanceId` 也不来自该数据源。

## ALIYUN::CloudPhone::Image（创建自定义镜像）

- 用途与依赖：从 `InstanceId` 指定的既有实例创建一份自定义镜像。实例在栈外时经参数传入实例 ID；在同一模板内声明时直接 `Ref` 其逻辑 ID 或 `Fn::GetAtt` 取实例 ID 输出，形成隐式依赖。实例自身的资源类型与字段不在本页覆盖，需要时查官方 ROS 资源目录确认，不得臆造类型名。
- 影响选型的条件：`InstanceId` 必填且不允许更新，创建后不能经更新改指其他实例；`ImageName`、`Description` 可选且允许更新。命名与描述的取值约束、返回值列表、局部示例与输入输出易错边界见[创建与查询云手机自定义镜像](knowledge://clouds/aliyun/products/cloudphone/image-create-and-query.md)；更新/迁移场景下原地更新与换源的取舍、迁移切换前的核查与既有镜像删除保护见[云手机镜像变更与迁移决策](knowledge://clouds/aliyun/products/cloudphone/image-change-and-migration.md)。
- 输出新镜像标识用 `{"Fn::GetAtt": ["<镜像资源逻辑ID>", "ImageId"]}`。
- 官方属性、允许更新语义与返回值：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image

## DATASOURCE::CloudPhone::Image（查询单个已有镜像）

- 用途与依赖：按 `ImageId`（必填、须已存在）只读查询单个镜像，不创建、不修改任何资源；可读取 `Status`、`OsType`、`Usage` 等输出，用于创建前核对或迁移切换前核查。`ImageId` 可来自参数或上游资源输出，且允许更新，迁移时可把查询目标原地改指另一份已存在的镜像。
- 影响选型的条件：`RefreshOptions`（可选、允许更新）决定堆栈更新时是否刷新数据源，默认 `Never` 即不刷新；要在栈更新时重新读取 `Usage`、`Status` 等输出须显式写 `Always`。`Status` 输出仅此数据源提供，镜像资源没有该输出。取值语义、查询能力边界与局部示例见[创建与查询云手机自定义镜像](knowledge://clouds/aliyun/products/cloudphone/image-create-and-query.md)。
- 官方属性与返回值：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image

## 操作判断与查询入口

- 必填性、取值约束与允许更新语义以官方 ROS schema 为准。查询顺序：先用本页与专题中已核实的约束；字段未覆盖或需确认目标环境时，查上文官方资源页，或用 ROS `GetResourceType`（`ResourceType` 为目标类型）取权威 schema；不得凭 `CreateImage` 等 API/SDK 参数或记忆推断 ROS 属性。需要自定义镜像名称时显式提供 `ImageName` 并满足约束。
- `Fn::GetAtt` 目标必须在对应类型的可用输出列表内，两类资源的输出列表不可混用；输入/输出混淆点与条件部署门控规则见创建与查询专题。
- 元数据或文档服务临时不可用属于临时故障，不等于资源或 API 不受支持；不得据临时失败或记忆断言必填性与支持范围，以官方资源页或 `GetResourceType` 返回为准，未确认项如实标注。
- 可用 ROS `ValidateTemplate` 做在线模板校验；校验通过只证明语法、结构与字段合法，不代表镜像库存、账号权限、可部署性或运行时健康已验证。
