# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内内网域名解析；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下解析互通。本页覆盖 `ALIYUN::PVTZ::Rule`（创建并维护转发规则）与 `DATASOURCE::PVTZ::Rule`（只读查询既有规则）；其他 PVTZ 资源查官方资源目录或 ROS `GetResourceType`。

## 核心选型

- **新建还是复用**：规则尚不存在、要随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；规则已存在、只需读取属性供输出或下游引用用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。数据源只读，不接管既有规则生命周期，可写输入仅 `RuleId`（必填）与 `RefreshOptions`（可选，栈更新重查策略）。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证。同栈前置资源用 `Ref`/`Fn::GetAtt` 引用推导顺序，无引用关系时用 `DependsOn`。
- **条件化部署**：模板已声明条件时直接复用，数据源与引用其结果的输出挂同一 `Condition`，避免未命中分支引用未创建资源。
- **查询成功但下游转发信息仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置；刷新只重读属性，不能修复未生效规则。分支条件、停止条件与误修防护见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义与跨层排查”。

## 关键约束

- `Type` 唯一合法取值 `OUTBOUND`（转发 DNS 流量至一个或多个外部 IP），经参数传入也须满足。
- `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填，创建时全部显式写入；`ZoneName`、`Type`、`EndpointId` 创建后不可改，变更与删除见创建专题。
- `ForwardIp` 是必填的对象列表，不是字符串；`Vpcs` 只是输出，不得当作 VPC 绑定的可写输入。目标 IP 限制与列表结构见创建专题。
- 两类资源 `Fn::GetAtt` 输出相同（官方资源定义已核实）：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。不含 `RuleId`；`RuleId` 只是数据源必填输入（String），不是输出。`Fn::GetAtt` 指向资源逻辑 ID 与上述输出属性名，不是参数名。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- 规则须经“生效范围设置”关联 VPC 才在该 VPC 内生效；出站终端节点须与关联 VPC 同地域，否则无法正常解析。

## 查阅顺序

- **只读查询模板的填写本页已足够**：类型、唯一必填输入 `RuleId`（String）、可选 `RefreshOptions`、条件复用与全部 `Fn::GetAtt` 输出均已按文末官方定义核实，直接采用；不必为此读专题，也不必联网或检索复核已列字段。
- 专题按需读取：刷新策略判定或跨层分流读[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)；新建、目标限制、变更删除，或跨层分流进入规则层后读[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。未覆盖的嵌套结构、`Ref` 返回值或其他 PVTZ 资源再查官方资源定义或 `GetResourceType`。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

[ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
