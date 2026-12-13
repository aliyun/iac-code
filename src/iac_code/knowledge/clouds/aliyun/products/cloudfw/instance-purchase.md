# 开通云防火墙实例：计费、版本与容量决策

本页覆盖 `ALIYUN::CLOUDFW::Instance` 的选型与配置判断，属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)。

## 何时采用

需要为账号开通云防火墙并购买防护规格时声明本资源。唯一必填属性是 `PayType`，其余属性按需求选用；属性均为顶层 `Properties` 字段，无嵌套配置对象，输出属性用于 `Fn::GetAtt`，与 `Properties` 不可混用。

## 复用已有实例还是同栈新建

`IgnoreExisting`（boolean，可选）控制 ROS 是否忽略已有的云防火墙实例，官方语义为：

- `false`：ROS 执行唯一性检查，云防火墙实例已存在时创建报错。
- `true`：ROS 不检查唯一性，实例已存在时跳过创建；非 ROS 创建的实例在创建、更新、删除阶段均被忽略。

因此该开关只影响是否重复创建，不能用来接管或变配既有实例：想通过模板调整已有实例的规格，先确认该实例是否由 ROS 管理。账号已有实例且只需沿用既有防护时，不要重复新建。

## 计费与订购时长

- `PayType`（string，唯一必填）语义取值 `PayAsYouGo`（按量付费）、`Subscription`（包年包月）。官方 AllowedValues 是完整枚举，含别名：按量 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`；包年包月 `Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。调用方指定的合法写法应逐字保留，不必归一化为语义值。
- 参数级 `AllowedValues` 与资源属性枚举是两层约束：为付费类型参数只列两个语义值，会拒绝调用方传入的合法别名；是否收紧按任务要求决定，不是产品全局禁止。
- 包年包月时长：`PeriodUnit` 取 `Month` 或 `Year`，服务默认 `Month`（知识性说明，不构成自动补齐的理由）；`Period` 属性级 AllowedValues 是并集 {1, 2, 3, 6}，实际合法组合为 `Month` → 1、3、6，`Year` → 1、2、3，即 2 仅年付合法、6 仅月付合法，1、3 两种单位均合法。按量付费无需 `Period`/`PeriodUnit`/`AutoRenew`。
- `AutoPay` 控制是否自动支付账单；`AutoRenew` 控制预付费实例是否自动续费，仅对 `Subscription` 有意义。

最短局部片段（常见示例，尖括号为占位符，完整属性见官方定义）：

```json
"<实例逻辑ID>": {
  "Type": "ALIYUN::CLOUDFW::Instance",
  "Properties": { "PayType": { "Ref": "<计费方式参数名>" } }
}
```

输出引用形如 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`。

## 版本与防护容量

- `Spec`（string，可选）AllowedValues：`PremiumVersion`、`EnterpriseVersion`、`UltimateVersion`。产品侧另有免费版、按量版等形态，不在该属性枚举内；版本能力差异见[什么是云防火墙](https://help.aliyun.com/zh/cloud-firewall/product-overview/what-is-cloud-firewall)：高级版防护公网资产，企业版与旗舰版覆盖公网、VPC 与主机资产。
- `IpNum` 可防护公网 IP 数量，范围 20–4000；`Spec` 为 `PremiumVersion` 时收窄为 20–1000。
- `VpcFirewallNum` 受防护 VPC 数量，范围 2–500；官方描述注明 `spec = "premium_version"`（高级版，对应枚举 `PremiumVersion`）时忽略该属性。
- `NatFirewallNum` 需开启 NAT 防火墙的 NAT 网关实例数量，范围 0–20，每个 NAT 网关实例对应一个 NAT 防火墙实例。
- `NatBandwidth` NAT 防火墙处理的私网流量带宽，范围 0–1000，单位 Mbps；高级版默认不包含，企业版默认带 10 Mbps，旗舰版默认带 20 Mbps。
- `Bandwidth` 公网处理能力 10–15000 Mbps；`VpcBandwidth` VPC 网络处理能力 1000–15000 Mbps。两者下限相差两个数量级，勿混用。
- `AclExtension` 范围 0–50000，版本默认访问控制授权规格不足时购买的全局扩展规格。

## 日志、扩展与多账号

- 实例默认含 7 天免费日志存储与审计；需要更长存储时长或满足等保要求时选购 `LogAnalysis`（boolean，可选）。
- `LogStorage` 日志存储容量，范围 1000–500000；官方选购参考：10 M 公网带宽、存储 6 个月日志推荐购买 1000 GB 日志存储容量。
- `MultiAccountManagement`（boolean，可选）选购企业多账号统一管理服务，实现多账号集中化安全管理；官方提示关闭该服务前，需先在控制台关闭所管理成员账号的防火墙资产保护并删除成员账号。
- `AccountNum` 为需统一管控的成员账号数量，官方未给出范围约束，取值前查官方定义。

## 输出与易错边界

- 官方确认的输出属性只有 `InstanceId`（实例 ID），可供模板 Outputs 引用；其他输出名未经核实不得写入 `Fn::GetAtt`。
- 本资源与 `DATASOURCE::CLOUDFW::AddressBook` 无创建依赖，`GroupUuid` 不是本资源的输出属性；地址簿查询与引用边界见[查询并复用已有地址簿](knowledge://clouds/aliyun/products/cloudfw/addressbook-lookup.md)。
- 版本相关差异（`IpNum` 上限、`VpcFirewallNum` 生效性、NAT 默认带宽）随 `Spec` 变化，先定版本再配容量，不要把某一版本的限制推广为全产品约束。
- 需要按参数取值启用或跳过实例时可用 ROS `Conditions`，并把同一条件挂到资源与相关输出；这是 ROS 通用模板能力，不是云防火墙的产品约束。
