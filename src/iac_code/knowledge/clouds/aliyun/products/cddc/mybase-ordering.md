# 规划 MyBase 主机下单与计费

本页覆盖 `ALIYUN::CDDC::MyBase` 下单前的计费、规格、网络与组织决策，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase)。所有属性都位于 `Resources.<逻辑ID>.Properties` 下的一级位置，不要凭字段名或 API/SDK 参数推断 ROS 层级。

## 计费与订购时长

- `PayType` 必填，当前仅支持预付费。schema 的 `AllowedValues` 收录了同义别名：`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。这些别名都指预付费，**不代表支持后付费**；`PostPaid`、`Postpaid` 等取值会校验失败。建议统一写 `PrePaid`。
- `Period` 必填，整数月，官方 `Range` 为 1–12；超范围取值校验失败。
- `PeriodType` 可选，预付费周期类型当前仅支持 `Monthly`。
- `AutoRenew` 可选（boolean），到期是否自动续费；长期运行的集群建议显式决策，避免到期释放。

## 引擎与规格列表

- `Engine` 必填，枚举为小写 `mysql`、`tair`；参数描述与示例不要引入 `MySQL`、`Redis` 等枚举外写法。
- `ECSClassList` 必填，类型为 list，schema 限定 `Length` Min=1、Max=1，即**恰好 1 个列表项**——不是字符串，也不是单个对象。列表项内部字段在离线摘要中未覆盖（待确认），使用前查官方资源定义或 `GetResourceType`，项内字段路径形如 `Properties.ECSClassList[n].<字段>`，要区分列表项与其中的配置对象。
- 参数化时按属性类型选参数类型：`ECSClassList` 绑定 `Json` 参数、`Period` 绑定 `Number` 参数、`PayType` 等字符串属性绑定 `String` 参数，都用 `Ref` 引用已声明参数，不硬编码业务取值，也不要把 list 属性按 `String` 处理。

## 网络与位置匹配

`VpcId`、`VSwitchId`、`ZoneId`、`SecurityGroupId` 均必填（string）。交换机属于指定 VPC，可用区须与交换机一致，安全组须属于同一 VPC——这些资源须已存在或由同栈其他资源先行创建。多个安全组用半角逗号分隔写在一个字符串里（形如 `sg-<占位符>,sg-<占位符>`），不要写成 JSON 列表。复用已有主机组时，可从主机组数据源取 `VpcId` 保持网络一致，见[复用与查询已有专属主机组](knowledge://clouds/aliyun/products/cddc/dedicated-host-group-reuse.md)。

## 组织与放置

仅在业务需要时写入，不主动补齐可选默认值：

- `DedicatedHostGroupDescription`：专属集群名称。
- `EcsDeploymentSetId`：把主机放入指定部署集，用于控制主机在底层硬件上的分散放置。
- `ResourceGroupId`：归属资源组，用于账单与权限分组。

挂载已有主机组的 `DedicatedHostGroupId` 取舍与依赖表达见[复用与查询已有专属主机组](knowledge://clouds/aliyun/products/cddc/dedicated-host-group-reuse.md)；镜像、登录、公网与命名等可选能力见[配置主机登录、镜像与公网访问](knowledge://clouds/aliyun/products/cddc/host-login-and-image.md)。

## 下单结果排查

预付费下单产生订单；排查“资源未出现”时先核对订单输出 `OrderIds`，再核对主机实例输出 `InstanceIds`。输出取法与引用规则见[取值引用与模板校验](knowledge://clouds/aliyun/products/cddc/reference-and-validation.md)。

## 最短局部片段

只示意属性与参数类型的对应关系，不是完整模板；逻辑 ID、参数名与取值以调用方指定为准，其余必填属性仍需补齐。

```json
{
  "ECSClassList": {"Ref": "<Json 参数名>"},
  "Engine": "mysql",
  "PayType": "PrePaid",
  "Period": {"Ref": "<Number 参数名>"},
  "SecurityGroupId": "sg-<占位符>,sg-<占位符>"
}
```
