# 云防火墙（Cloud Firewall）产品参考

云防火墙用于云上业务边界的安全防护与集中管控，覆盖互联网边界、VPC 边界与 NAT 边界的流量防护，并提供访问控制、地址簿、日志分析与日志存储审计、多账号统一管理能力。用 ROS 编排时，先判断新建实例还是复用已有实例，再决定是否开启所有防火墙开关，以及是否只读查询已有地址簿。ROS 侧常用三类资源：`ALIYUN::CLOUDFW::Instance` 创建云防火墙实例，`ALIYUN::CLOUDFW::AllFwSwitch` 为指定实例开启所有防火墙开关，`DATASOURCE::CLOUDFW::AddressBook` 按 UUID 只读查询已有地址簿。

## 核心选型

- **计费与订购**：`PayType` 是 `ALIYUN::CLOUDFW::Instance` 的唯一必填属性，常用语义值为 `PayAsYouGo`（按量付费）与 `Subscription`（包年包月）；官方 AllowedValues 还包含后付费/预付费别名（常见示例 `PostPaid`、`PrePaid`），完整定义见 [Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)。包年包月按需提供 `Period` 与 `PeriodUnit`，两者取值需按官方组合配对；`PeriodUnit` 默认 `Month` 是知识说明，不等于应自动补齐。
- **版本与容量**：`Spec` 取值为 `PremiumVersion`、`EnterpriseVersion`、`UltimateVersion`。高级版在公网 IP 上限、VPC 防火墙数量字段是否生效、NAT 防火墙默认能力上与其他版本不同；公网与 VPC 带宽字段的取值范围也不同，具体范围与版本差异见实例专题。
- **增值能力**：`LogAnalysis` 与 `LogStorage`、`MultiAccountManagement` 与 `AccountNum`、`AclExtension` 仅在需求明确或版本默认规格不足时启用；截断语义与版本差异按专题提示核对官方资料。

## 资源选择与复用决策

- **新建实例**：账号下尚无可用付费实例，或需要把实例生命周期与模板 Outputs 一起管理时，使用 `ALIYUN::CLOUDFW::Instance`；本参考确认的输出只有 `InstanceId`。版本、容量、订购与参数判断见 [云防火墙实例选购与创建](knowledge://clouds/aliyun/products/cloudfw/instance-provisioning.md)。
- **开启所有防火墙开关**：实例已确定、需要统一开启所有防火墙开关而不是逐个边界手动操作时，使用 `ALIYUN::CLOUDFW::AllFwSwitch`。目标实例可来自同栈创建或调用方提供的已有实例；唯一属性 `InstanceId` 为可选且不支持更新，未确认该资源有 `Fn::GetAtt` 输出，结果输出用 `Ref` 引用资源逻辑 ID。同栈/复用写法与边界见 [开启所有防火墙开关](knowledge://clouds/aliyun/products/cloudfw/all-firewall-switch.md)。
- **查询已有地址簿**：地址簿由控制台或其他流程维护，访问控制策略等下游配置需要引用其地址列表或元数据时，使用 `DATASOURCE::CLOUDFW::AddressBook`，按必填 `GroupUuid` 只读查询云端已有地址簿；它不创建地址簿，也不依赖 `Instance`。输入、刷新与输出边界见 [查询复用已有地址簿](knowledge://clouds/aliyun/products/cloudfw/address-book-query.md)。

复用判断：实例已存在且只需开启开关或引用地址簿时，复用已有实例，不重复创建；需要栈内管理实例生命周期时才同栈创建，并让 `AllFwSwitch.InstanceId` 经 `Fn::GetAtt` 取该实例的 `InstanceId`，形成先实例、后开关的依赖。地址簿与实例相互独立，不需要为了查询地址簿而创建实例。

## 引用与输出边界

- `Ref` 可引用已声明资源、已声明参数或 ROS 伪参数；`Fn::GetAtt` 只能对已声明资源取其官方输出属性。两类目标集合不同，不能混用或互相替代。
- 已确认输出：`Instance` 仅 `InstanceId`；`AllFwSwitch` 无已确认输出；`AddressBook` 提供地址列表、名称、描述、引用数、标签等已确认输出，完整清单见地址簿专题。
- 不得虚构跨资源取值：`Instance` 不输出 `GroupUuid`，`AddressBook` 不输出 `InstanceId`；复合输出的内部结构以官方 schema 为准。

## 适用边界

本参考仅覆盖上述三个 ROS 资源类型。地址簿创建、访问控制策略、单边界开关等其他 CLOUDFW 资源的类型名与字段未在离线资料中确认，使用前查询官方 ROS 资源目录或 `GetResourceType` schema。本文用于选型、模板设计与离线核对，不代表已验证云端库存、购买权限、部署结果、开关状态或运行时健康；摘录截断的字段语义以官方文档为准。

官方资料：[Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)、[AllFwSwitch](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch)、[AddressBook](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)。
