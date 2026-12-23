# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内内网域名解析；转发管理把命中指定域名的 DNS 请求经出站终端节点转发到外部 DNS 系统，配合入站终端节点实现云上云下解析互通。本页覆盖 `ALIYUN::PVTZ::Rule`（创建并维护转发规则）与 `DATASOURCE::PVTZ::Rule`（只读查询既有规则）；其他 PVTZ 资源查官方资源目录或 ROS `GetResourceType`。

## 核心选型

- **新建还是复用**：规则尚不存在、要随栈维护转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）；规则已存在、只需读取属性供输出或下游引用用 `DATASOURCE::PVTZ::Rule`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。数据源只读，不接管既有规则生命周期，可写输入仅 `RuleId`（必填）与 `RefreshOptions`（可选，栈更新重查策略）。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证。同栈前置资源用 `Ref`/`Fn::GetAtt` 引用推导顺序，无引用关系时用 `DependsOn`。
- **条件化部署**：模板已声明条件时直接复用，数据源与引用其结果的输出挂同一 `Condition`，避免未命中分支引用未创建资源。同一模板按环境在“随栈新建”与“只读复用”间二选一时，创建与查询挂互斥条件、下游引用与输出用 `Fn::If` 在两分支同名 `Fn::GetAtt` 属性间合并，由复用切新建是另建规则而非接管既有规则，见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。
- **查询成功但下游转发信息仍异常**：先排除查错对象与栈更新未重查，再查生效范围与转发配置；刷新只重读属性，不能修复未生效规则。分支条件、停止条件与误修防护见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义与跨层排查”。

## 关键约束

- `Type` 唯一合法取值 `OUTBOUND`（转发 DNS 流量至一个或多个外部 IP），经参数传入也须满足。
- `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 均必填，创建时全部显式写入；`EndpointId`、`RuleName`、`Type`、`ZoneName` 官方定义为 String，经参数传入时据此选参数类型（`ForwardIp` 的类型见下条）；`ZoneName`、`Type`、`EndpointId` 创建后不可改，变更与删除见创建专题。
- `ForwardIp` 是必填的对象列表，不是字符串；`Vpcs` 只是输出，不得当作 VPC 绑定的可写输入。目标 IP 限制与列表结构见创建专题。
- 两类资源 `Fn::GetAtt` 输出相同（官方资源定义已核实）：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。不含 `RuleId`；`RuleId` 只是数据源必填输入（String），不是输出。`Fn::GetAtt` 指向资源逻辑 ID 与上述输出属性名，不是参数名。
- **输出同名，输入不通用**：`RuleId`、`RefreshOptions` 只有 `DATASOURCE::PVTZ::Rule` 可写，`ALIYUN::PVTZ::Rule` 没有这两个属性；创建资源的五个必填属性也不能写进数据源。`CreateTime`、`EndpointName`、`Vpcs` 等只是输出，两类资源都不接受作为输入。属性不被支持时先怀疑混用了另一类资源的输入。
- `RuleId` 必须绑定目标转发规则 ID，不得用业务开关、枚举参数或其他对象 ID 代替。
- 必填参数以不写 `Default` 表达：创建资源栈时未传值且无默认值即报错。`Required` 只影响控制台前端的必填标记，不参与参数校验，不能替代“无默认值”；需求说“必填参数”时省略 `Default` 即已满足，不要为此额外写 `Required`（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 规则须经“生效范围设置”关联 VPC 才在该 VPC 内生效；出站终端节点须与关联 VPC 同地域，否则无法正常解析。

## 查阅顺序

- **已核实字段直接采用，不必联网复核**：两类资源的必填项与属性类型、`Type` 取值、参数必填性表达、条件复用与全部 `Fn::GetAtt` 输出均已按官方资源定义核实（见“关键约束”），填写模板时直接采用，不必为复核这些字段联网或检索。只读查询模板（唯一必填输入 `RuleId`、可选 `RefreshOptions`）本页已足够；新建模板在五个必填属性均由参数传入时，本页也足以完成参数类型与引用编排。
- 专题按需读取：同一模板按条件在新建与复用间二选一读[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)；刷新策略判定或跨层分流读[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)；新建时写入字面转发目标、核对目标限制、变更删除，或跨层分流进入规则层后读[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。未覆盖的嵌套结构、`Ref` 返回值或其他 PVTZ 资源再查官方资源定义或 `GetResourceType`。
- **属性或参数报错时的核对顺序**：先确认资源类型没写反，再按本页核对该类型的可写输入与八项输出属性名，仍不确定才按上一条查官方资源定义或 `GetResourceType`。不要靠增删属性、改名或换引用目标试探。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

[ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
