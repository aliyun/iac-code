# 购买与配置堡垒机实例

`ALIYUN::BastionHost::Instance` 用于购买堡垒机实例，输出属性为 `InstanceId`。本页按购买决策组织：先定版本与规格，再定容量扩展与网络接入，最后处理订阅方式。属性约束依据官方 ROS 资源文档与离线 `GetResourceType` 属性摘要：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance

## 按可用性与资产规模选版本和规格

- `Version`（必填）选版本：`Enterprise` 为双引擎运行模式，正常业务时双引擎同时运行提高运维效率，单点故障时自动切换；额外提供数据库运维管控、Linux 密码自动轮转、Web 方式运维、网络域代理混合统一运维等能力，可支撑 1000 及以上资产规格的高效稳定运维。`Basic` 为单引擎模式，满足基础运维与审计需求。需要数据库运维、密码轮转、高可用或大规模资产时选 `Enterprise`。
- `Plan`（必填，integer）选资产授权数与并发上限档位，单位为资产数，只允许固定档位：50、100、200、500、1000、2000、5000、10000。按需要纳管的资产规模与并发运维需求选档，不是连续取值，不能自定义中间值。
- 版本是枚举、规格是数值档位，两个维度不得混用或互相替代。

## 审计存储与运维带宽不够时扩展

- `ExtendedStoragePlans`（必填，integer，单位 TB，范围 0–500）：默认存储容量不足以保存审计数据时购买扩展存储套餐；取 0 表示不扩展。
- `ExtraBandwidth`（必填，integer，单位 Mbps，范围 0–200）：默认带宽不足以支撑并发运维时叠加额外带宽，保障运维效率；取 0 表示不扩展。
- 两者为必填，即使取 0 也必须显式声明，不因等于默认值而省略。最短局部示意（仅属性片段）：

```json
"ExtendedStoragePlans": 0,
"ExtraBandwidth": 0
```

## 网络接入（StartInstanceParam）

`StartInstanceParam`（必填，map，完整路径 `Properties.StartInstanceParam`）是启动实例所需参数，决定实例接入的网络，官方文档展开的子字段为：

- `VswitchId`（String，必填）：实例接入的交换机 ID。
- `SecurityGroupIds`（List，必填）：实例绑定的安全组 ID 列表，最多 20 个。

交换机与安全组可引用同栈 VPC/安全组相关资源，或由参数传入已有 ID。最短局部片段（占位符，非完整模板）：

```json
"StartInstanceParam": {
  "VswitchId": { "Ref": "<交换机参数或资源>" },
  "SecurityGroupIds": [ { "Ref": "<安全组参数或资源>" } ]
}
```

取值由调用方提供时，用 Json 类型参数承接，并对敏感输入设 `NoEcho: true` 避免取值回显；参数定义位于 `Parameters` 下，资源属性中以 `{"Ref": "<参数名>"}` 引用。参数类型以用户要求为准，不得自行更改，通用规则见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。不得凭 API/SDK 参数名推断 ROS 层级。

## 订阅时长与支付续费

- 实例为订阅制计费。`PeriodUnit`（可选）允许 `Month`、`Year`，默认 `Month`；写时长前先定单位，再核对组合有效性。
- `Period`（可选，integer）须与 `PeriodUnit` 配套：`Month` 时取 1、3、6；`Year` 时取 1、2、3（官方 schema 允许值 1、2、3、6 为两单位取值的并集）。
- `AutoPay`（可选，boolean）控制是否自动支付账单；`AutoRenew`（可选，boolean）控制预付费实例自动续费，续费周期为按月。两者仅在用户要求时写入。
- `ResourceGroupId`（可选，string）把实例划入指定资源组，用于分组管理与分账；仅在用户要求归组时写入。

## 输出与易错边界

- 可用输出属性为 `InstanceId`，用 `Fn::GetAtt` 获取，可写入 `Outputs` 或供 `Host` 引用；纳管主机时如何引用该输出见[将主机纳入堡垒机纳管](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)。
- 本资源 `Ref` 的返回值未在离线摘要列出，如需改用 `Ref` 取实例 ID，先按官方 schema 确认返回值。
- 数值属性（`Plan`、`ExtendedStoragePlans`、`ExtraBandwidth`、`Period`）写整数，不得写成字符串；枚举大小写敏感（`Enterprise`/`Basic`、`Month`/`Year`）。
- 复用已有堡垒机实例时不创建本资源，由 `ALIYUN::BastionHost::Host` 侧直接引用已有实例 ID。
- 本页仅覆盖上述已核实字段；其他字段或子结构以官方 schema（`GetResourceType`）为准。
