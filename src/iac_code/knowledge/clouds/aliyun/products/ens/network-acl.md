# ENS 网络与 ACL 绑定

返回[边缘节点服务 ENS 产品参考](knowledge://clouds/aliyun/products/ens/ens.md)。

## 何时采用

- `ALIYUN::ENS::Network` 用于创建 ENS 网络，适合当前栈需要拥有网络生命周期、后续供 ACL 绑定或其他需要网络 ID 的资源使用的场景。字段与输出以[官方 Network schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-network)为准。
- `ALIYUN::ENS::NetworkAcl` 用于创建 ENS 网络 ACL，适合当前栈需要拥有 ACL 及其规则生命周期的场景。字段、规则结构与输出以[官方 NetworkAcl schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkacl)为准。
- `ALIYUN::ENS::NetworkAclAssociation` 只把一个已有 ACL 关联到一组已有 ENS 网络，不创建网络、ACL 或实例。适合前置资源已存在或已在同栈创建、只需要建立绑定关系的场景。

## 新建、复用与依赖

- 新建网络或 ACL：分别声明 `ALIYUN::ENS::Network`、`ALIYUN::ENS::NetworkAcl`，让栈管理生命周期；后续引用官方 schema 定义的标识输出；本场景涉及的标识字段包括 `NetworkId` 与 `NetworkAclId`，具体可引用输出以官方 schema 为准。
- 复用既有网络或 ACL：不重复创建资源，通过已声明参数或字面量传入 ID。这适合跨栈共享或资源已由其他流程管理的场景，也避免当前栈删除操作影响既有资源。
- 建立绑定时，`ALIYUN::ENS::NetworkAclAssociation` 的前置对象是网络 ACL 与 ENS 网络。同栈创建时，先用官方 schema 确认 ACL 与网络的可引用标识输出，再把引用放入关联资源输入；引用会建立资源依赖。使用既有资源时，ID 由参数或字面量提供。
- 只需要绑定已有 ACL 与网络时，不要为了取得 ID 而新建 `ALIYUN::ENS::Network` 或 `ALIYUN::ENS::NetworkAcl`；反之，需要栈管理 ACL 规则本身时，不要只用关联资源代替 ACL 创建。

## ALIYUN::ENS::NetworkAclAssociation 关键约束

依据[官方 NetworkAclAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation)：

- `NetworkAclId` 是必填 string，指向待关联的网络 ACL。
- `NetworkIds` 是必填 list，完整路径为 `Properties.NetworkIds`；官方长度约束为 1–30，即至少 1 个、最多 30 个网络 ID，空数组和超长数组都不合法。每个列表项是网络 ID 字符串。
- 通过 ROS 参数传入时，`NetworkAclId` 对应 `String` 参数；`NetworkIds` 对应 `Json` 参数并整体传入 JSON 数组。引用单个网络输出时，应把它作为数组元素传入，不能把列表改成逗号拼接字符串。
- 可引用输出只有 `NetworkAclId`。`NetworkIds` 是输入属性，不在输出清单中，不能用 `Fn::GetAtt` 取回绑定列表。`Ref` 该资源的返回值未被官方摘要覆盖；需要 ACL ID 作为值时优先使用 `NetworkAclId` 输出，不要假定 `Ref` 返回该 ID。
- 本类型其他字段未被离线摘要覆盖；其他部署模式的条件必选项、嵌套规则和版本差异以官方 schema 为准。

## 易错边界

- `NetworkId` 是网络 ID，`VSwitchId` 是交换机 ID，`InstanceId` 是实例 ID，`NetworkAclId` 是 ACL ID；不要凭字段名或输出名称互换。
- `NetworkIds` 是 list 而不是 String；不要把多个网络 ID 写成逗号分隔字符串，也不要把单个网络 ID 直接当作数组传入。
- `ALIYUN::ENS::NetworkAclAssociation` 的 `NetworkAclId` 既是必填输入也是唯一输出；不要按实例资源或实例数据源的输出清单推断本类型还有其他输出。
- `ALIYUN::ENS::Network` 与 `ALIYUN::ENS::NetworkAcl` 的详细字段不要按 API/SDK 字段名或 ECS 网络规则推断；创建或修改前，分别查阅对应官方 schema。
