# 实例选型与订阅条件（ALIYUN::BastionHost::Instance）

返回产品入口：[堡垒机（BastionHost）](knowledge://clouds/aliyun/products/bastionhost/bastionhost.md)。主机纳管与输出引用见[主机纳管与实例依赖](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)，本页不重复。

何时采用：编写包年包月 `ALIYUN::BastionHost::Instance` 模板，在创建前确定版本、资产规格、网络接入与订阅周期，或做离线静态校验时。以下约束依据[官方 ROS Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance)与官方 `GetResourceType` 属性摘要。

## 订阅周期组合（PeriodUnit × Period）

`PeriodUnit` 允许值 `Month`（月）/`Year`（年），默认 `Month`；`Period`、`PeriodUnit` 均为可选属性，但不允许更新，订阅时长创建时定案。官方联动取值：

| PeriodUnit | Period 合法值 |
|---|---|
| Month | 1、3、6 |
| Year | 1、2、3 |

静态判据：组合合法当且仅当（`PeriodUnit=Month` 且 `Period` ∈ {1,3,6}）或（`PeriodUnit=Year` 且 `Period` ∈ {1,2,3}）。示例：Month 配 2 应判非法；Year 配 2 合法。未显式写 `PeriodUnit` 时按默认 `Month` 判定组合。

易错点：`GetResourceType` 摘要中 `Period` 的 AllowedValues 是平铺并集 [1, 2, 3, 6]，不表达联动关系；只按并集校验会放过 Month 配 2 这类非法组合，必须按组合判据校验。

## 版本选型：Basic 还是 Enterprise

`Version` 必填，允许值 `Basic`、`Enterprise`，不允许更新——版本必须创建时定案，不能靠模板更新更换。

- `Basic`：单引擎运行模式，满足基础的运维和审计需求。只需常规运维通道与会话审计、无下述扩展场景时选它。
- `Enterprise`：双引擎运行模式，提供数据库运维管控、Linux 密码自动轮转、Web 方式运维、网络域代理混合统一运维等更多运维场景能力；正常业务时双引擎同时运行提高运维效率，单点故障时双引擎自动切换保障业务正常运行；支持 1000 及以上规格资产的高效、稳定运维。官方 `GetResourceType` 摘要另注明其双引擎架构支持多可用区部署（该条摘录不完整，部署细节以官方文档为准）。
- 判断：需要数据库运维管控、Linux 密码自动轮转、Web 运维、网络域代理混合运维任一能力，或资产规格在 1000 及以上，或要求故障自动切换的连续性，选 `Enterprise`；否则 `Basic` 即可满足。官方未给出 Basic 的资产规格上限，不据此推断 Basic 的硬性限制。
- `Version` 与 `Plan` 是两个维度：`Version` 是版本枚举，`Plan` 是资产授权数与并发上限的数值规格；选了 `Enterprise` 仍须用 `Plan` 指定资产规格，不得混用。

## 创建前定案与后期可调

允许更新（可后期随业务调整）：

- `Plan`：资产授权数与并发上限规格，官方完整枚举 50、100、200、500、1000、2000、5000、10000。
- `ExtendedStoragePlans`：存储扩展包，范围 0–500，单位 TB；实例自带默认录像存储空间，默认配置无法满足录像保存需求时扩展。
- `ExtraBandwidth`：带宽扩展包，范围 0–200，单位 Mbps；默认带宽无法满足运维需求时扩展。

不允许更新（创建前必须定案）：`Version`、`StartInstanceParam`（含子字段）、`Period`、`PeriodUnit`、`AutoPay`、`AutoRenew`、`ResourceGroupId`（可选，资源组 ID）。

必填属性为 `Plan`、`Version`、`ExtendedStoragePlans`、`ExtraBandwidth`、`StartInstanceParam`；两个扩展包允许取 0，但作为必填属性仍须显式写入，不能省略。枚举大小写敏感（`Enterprise`/`Basic`、`Month`/`Year`）。

## StartInstanceParam：创建前必须定案的网络依赖

`StartInstanceParam`（Map，必填，不允许更新）是启动堡垒机实例所需参数，可用 Json 类型参数整体传入。子字段（完整路径 `Properties.StartInstanceParam.*`）：

- `VswitchId`（String，必填）：交换机 ID，实例接入该交换机所在网络。
- `SecurityGroupIds`（List，必填）：安全组 ID 列表，最多支持 20 个。

依赖与选择：交换机与安全组须先存在——复用已有资源时由参数传入 ID；同栈创建时先建交换机、安全组资源再引用其输出。由于 `StartInstanceParam` 不允许更新，交换机与安全组必须创建时定案，后续不能通过更新该属性更换。

静态校验应报错的情形：缺 `StartInstanceParam`；其内缺 `VswitchId` 或缺 `SecurityGroupIds`；`SecurityGroupIds` 超过 20 个。

## 付款与续费行为

`AutoPay`、`AutoRenew` 为可选开关，均不允许更新：

- `AutoPay`：`true` 自动付款，`false` 手动付款。
- `AutoRenew`：启用后自动续费周期为按月；系统在资源到期前 9 天扣除续费费用，支付失败会持续尝试扣费，直到成功或资源过期前一天。

这些只是计费行为设置，实际扣费与部署结果以云端为准。属性完整定义与可运行示例以[官方 ROS Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance)为准。
