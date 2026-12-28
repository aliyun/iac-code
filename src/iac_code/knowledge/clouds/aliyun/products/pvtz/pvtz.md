# 云解析 PrivateZone（PVTZ）

PrivateZone 可将 VPC 内指定域名的 DNS 查询经出站终端节点转发至外部 DNS，配合入站终端节点实现云上云下解析互通。其他 PVTZ 资源查官方资源目录或 ROS `GetResourceType`。

## 核心选型

- **新建**：由资源栈维护转发配置时用 `ALIYUN::PVTZ::Rule`，见[创建与变更规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- **复用**：只读现有规则用 `DATASOURCE::PVTZ::Rule`，输入为 `RuleId`（必填）与 `RefreshOptions`（可选）。规则仍由原维护方管理。见[查询与刷新](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **端点复用与同栈创建**：转发规则依赖已有出站终端节点，优先复用；端点 ID 经参数传入时存在性由调用方保证。同栈前置资源用 `Ref`/`Fn::GetAtt` 引用推导顺序，无引用关系时用 `DependsOn`。
- **条件部署**：单分支复用已声明的 `Condition`，资源与输出使用同一条件。按环境选择新建或复用时用互斥条件，结合 `Fn::If` 读取同名属性。见[按环境选择规则](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。
- **查询结果异常**：先核对目标规则及栈更新时是否重查，再查生效范围与转发配置。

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

- 生成只读模板或通过参数创建规则时，可直接使用上述已核实的字段、类型及输出，无需联网复核。
- 转发目标的字面值、地址限制及替换顺序见[创建规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。其他嵌套结构和 `Ref` 返回值查官方定义或 `GetResourceType`。
- 属性报错时先核对资源类型、可写输入和八项输出，再查询资源定义。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

[ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4) · [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule) · [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
