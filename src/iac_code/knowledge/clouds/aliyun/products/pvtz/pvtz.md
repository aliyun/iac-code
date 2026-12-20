# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内内网域名解析：域名关联的 VPC 决定解析生效范围；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下互通；主机名同步把所选地域 ECS 主机名自动维护为内网解析记录。本页覆盖 `ALIYUN::PVTZ::ZoneVpcBinder`（绑定/解绑域名与 VPC 列表）、`ALIYUN::PVTZ::Rule`（创建并维护转发规则）、`DATASOURCE::PVTZ::Rule`（只读查询既有规则）与 `ALIYUN::PVTZ::SyncEcsHost`（新增主机名同步任务）；其他 PVTZ 资源查官方资源目录或 ROS `GetResourceType`。

## 核心选型

- **域名生效范围**：内网域名要在一组 VPC 内可解析、关联随栈维护，用 `ALIYUN::PVTZ::ZoneVpcBinder`；按环境决定是否关联是单分支条件开关。条件启用、输入层级与输出边界见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。
- **新建还是复用规则**：规则不存在、要随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；已存在、只读取属性供输出或下游引用用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。数据源只读，不接管既有规则生命周期，可写输入仅 `RuleId`（必填）与 `RefreshOptions`（可选，栈更新重查策略）。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证。同栈前置资源用 `Ref`/`Fn::GetAtt` 推导顺序，无引用关系时用 `DependsOn`。
- **条件化部署**：已声明条件直接复用。单分支按环境启用（VPC 关联、主机名同步）时，资源与直接引用其结果的输出挂同一 `Condition`；只有转发规则“随栈新建”与“只读复用”二选一才用互斥条件加 `Fn::If` 合并两分支同名 `Fn::GetAtt` 属性。由复用切新建是另建规则而非接管，见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。
- **主机名同步还是手工记录**：多地域 ECS 需按内网主机名互访、记录随主机名自动维护时用 `ALIYUN::PVTZ::SyncEcsHost` 新建任务；记录值固定、目标非主机名或需精确控制单条记录时手工维护。任务绑定既有域名，`Status` 必填且仅 `ON`/`OFF`；条件不命中是不建任务，不等于置 `OFF`。状态差异、跨账号 `UserId` 与无输出边界见[主机名同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- **查询成功但转发仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置；刷新只重读属性，不修复未生效规则。分支条件、停止条件与误修防护见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义与跨层排查”。

## 关键约束

- `ALIYUN::PVTZ::Rule` 的 `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填，创建时全部显式写入；`Type` 唯一合法取值 `OUTBOUND`（转发 DNS 流量至一个或多个外部 IP），经参数传入也须满足；除 `ForwardIp` 外均为 String，据此选参数类型；`ZoneName`、`Type`、`EndpointId` 创建后不可改，变更与删除见创建专题。
- `ForwardIp` 是必填的对象列表，不是字符串；`Vpcs` 在转发规则两类资源中只是输出，不得当作 VPC 绑定的可写输入。域名关联 VPC 用 `ZoneVpcBinder` 的 `Vpcs` 输入，层级与限制见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)。目标 IP 限制与列表结构见创建专题。
- 规则两类资源 `Fn::GetAtt` 输出相同（官方已核实）：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。不含 `RuleId`；`RuleId` 只是数据源必填输入（String），不是输出。`Fn::GetAtt` 指向资源逻辑 ID 与上述属性名，不是参数名。
- **输出同名，输入不通用**：`RuleId`、`RefreshOptions` 只有 `DATASOURCE::PVTZ::Rule` 可写，创建资源的五个必填属性不能写进数据源；`CreateTime`、`EndpointName`、`Vpcs` 等只是输出，两类资源都不接受作为输入。属性不被支持时先怀疑混用另一类资源的输入。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- `ALIYUN::PVTZ::SyncEcsHost` 必填 `ZoneId`、`Status`、`Regions`：`ZoneId` 绑定既有域名且不可更新，`Status` 仅 `ON`/`OFF`，`Regions` 为 1–500 项地域对象列表。无 `Fn::GetAtt` 输出；需要引用资源自身时用 `Ref` 逻辑 ID，不用输入参数替代。逐项字段与参数写法见[主机名同步专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)。
- 必填参数不写 `Default`；`Required` 仅控制台标记，不参与参数校验，调用方未明确要求时不写（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 内网域名须关联 VPC 才在该 VPC 内解析；转发规则另须经“生效范围设置”关联 VPC 才生效，出站终端节点须与关联 VPC 同地域。两者是不同操作，勿混用。

## 查阅顺序

- **已核实字段直接采用，不必联网复核**：本页与专题已按官方定义核实必填项、类型、取值、可更新性与输出。只读查询、五属性经参数传入的新建转发规则、`ZoneVpcBinder` 新建栈单分支条件启用、`SyncEcsHost` 常规创建与单条件开关，读本页与对应专题即可，不必为已核实 schema 另读 ROS 通用页或联网；只处理一种能力时不读其他专题。
- 专题按需读取：[VPC 关联](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)（条件启用、输入层级、空列表解绑、输出边界）、[主机名同步](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)（状态、`UserId`、参数写法、记录去留核实入口）、[条件化选型](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)（新建/复用二选一）、[查询](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)（刷新策略、跨层分流）、[创建](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)（转发目标限制、变更删除）。未覆盖的嵌套结构、`Ref` 返回值或其他 PVTZ 资源查官方资源定义或 `GetResourceType`。
- **属性或参数报错时的核对顺序**：先确认类型没写反，再核对该类型可写输入与输出——`ZoneVpcBinder` 仅 `ZoneId`/`Vpcs` 两项输出；`SyncEcsHost` 无 `Fn::GetAtt`；转发规则两类资源八项输出与数据源独有输入。仍不确定才查官方资源定义或 `GetResourceType`。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

[ALIYUN::PVTZ::ZoneVpcBinder](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder) · [ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [ALIYUN::PVTZ::SyncEcsHost](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
