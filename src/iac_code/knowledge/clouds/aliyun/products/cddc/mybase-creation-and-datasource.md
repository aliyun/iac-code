# MyBase 主机创建与主机组数据源查询

[返回产品入口](knowledge://clouds/aliyun/products/cddc/cddc.md)

本页适用于新建 `ALIYUN::CDDC::MyBase` 专有版主机，以及在创建前用 `DATASOURCE::CDDC::DedicatedHostGroup` 查询并复用已有专属主机组。已购主机的规格、网络、可用区、命名或续费调整不适用创建流程，见 [MyBase 配置变更与既有资源保护](knowledge://clouds/aliyun/products/cddc/mybase-configuration-change.md)。

## 何时采用

- **新购主机**：需要由 ROS 提交主机配置并统一管理订单时，声明 `ALIYUN::CDDC::MyBase`。该动作会产生主机实例与订单输出，但不代表库存、权限、配额或运行健康已经验证。
- **挂接已有主机组**：主机组已存在时，直接传入主机组 ID，或先声明数据源再引用其 `DedicatedHostGroupId`。`ALIYUN::CDDC::MyBase` 只创建主机，不能代替主机组创建资源。
- **同栈创建主机组**：本文未覆盖创建型主机组资源。使用前先查官方资源目录与 schema；未确认类型和属性前，不要用 MyBase 或数据源代替。
- **仅查询主机组**：声明数据源并读取输出，不创建新的主机。删除数据源也不代表删除真实主机组。

## 创建输入决策

创建时至少补齐官方必填项，并放在 `Resources.<逻辑ID>.Properties` 下，不要按 API 或 SDK 参数名推断 ROS 层级：

- **规格**：`ECSClassList` 是 list，当前 GetResourceType 摘要要求长度最小 1、最大 1，即恰好 1 个列表项；参数化时通常绑定 `Json` 参数并使用 `Ref`。列表项内部结构摘录未完整给出，使用前查官方 schema。
- **引擎**：`Engine` 必填。官方正文常见示例为 `AliSQL`、`Tair`，GetResourceType 摘要常见示例为 `mysql`、`tair`，两处口径不一致；采用任务指定值或目标 schema 核实后的值，不要扩展为完整白名单。
- **订购**：`PayType` 必填且当前仅支持预付费；GetResourceType 摘要还列出 `Subscription`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE` 等预付费别名，这些是常见示例而非完整枚举。`Period` 必填，整数月范围摘录为 1–12；`PeriodType` 常见示例为 `Monthly`。
- **网络与安全**：`VpcId`、`VSwitchId`、`ZoneId`、`SecurityGroupId` 均必填。多个安全组用半角逗号分隔成一个字符串，不是 list；网络、交换机、可用区和安全组的实际组合须在目标环境确认。

常用可选能力按业务面取舍，未要求或未确认时不要主动补齐默认值：

- **主机组与命名**：`DedicatedHostGroupId` 复用已有主机组；`DedicatedHostGroupDescription` 设置专属集群名称。`EcsInstanceName` 摘录要求 2–128 个字符并以大小写字母或中文开头，不能以 `http://` 或 `https://` 开头；`EcsHostName` 在 Windows 为 2–15 个字符，在其他系统为 2–64 个字符且点号分段；`EcsUniqueSuffix` 影响批量创建时的有序后缀。
- **续费**：`AutoRenew` 控制自动续费，摘录默认值为 `false`。
- **镜像与登录**：使用默认镜像时不要填写 `ImageId`；`KeyPairName`、`OsPassword`、`PasswordInherit` 影响登录方式。`OsPassword` 可填写空字符串表示稍后再设置主机登录密码；`PasswordInherit=true` 表示使用镜像默认密码，此时不要再设置密码类参数；完整互斥约束和密码规则查官方页面。
- **公网**：`InternetChargeType` 常见示例为 `PayByBandwidth`、`PayByTraffic`；`InternetMaxBandwidthOut` 官方取值范围为 0–100、默认 0，设定大于 0 时会自动创建公网 IP，规划网络与计费时一并考虑。
- **放置与初始化**：`EcsDeploymentSetId`、`ResourceGroupId`、`UserData`、`UserDataInBase64` 分别影响部署集、资源组与自定义数据；`UserData` 原始数据最大 16KB。

字段名、类型、必填与枚举以 [ALIYUN::CDDC::MyBase 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase) 为准；本页只保留会改变模板设计或排查结论的约束。

## 主机组查询与依赖

`DATASOURCE::CDDC::DedicatedHostGroup` 的 `Properties.DedicatedHostGroupId` 为必填字符串，指向要查询的已有主机组。`RefreshOptions` 可选，常见取值为 `Always`、`Never`；`Never` 表示栈更新时从不刷新该数据源，默认值未给出，使用前查官方页面。

可用 `Fn::GetAtt` 输出包括 `AllocationPolicy`、`BastionInstanceId`、`Category`、`CpuAllocateRation`、`CpuAllocatedAmount`、`CpuAllocationRatio`、`CreateTime`、`DedicatedHostCountGroupByHostType`、`DedicatedHostGroupDesc`、`DedicatedHostGroupId`、`DeployType`、`DiskAllocateRation`、`DiskAllocatedAmount`、`DiskAllocationRatio`、`DiskUsedAmount`、`DiskUtility`、`Engine`、`HostNumber`、`HostReplacePolicy`、`InstanceNumber`、`MemAllocateRation`、`MemAllocatedAmount`、`MemAllocationRatio`、`MemUsedAmount`、`MemUtility`、`OpenPermission`、`Text`、`VpcId`、`ZoneIdList`。完整定义见 [官方数据源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup)。

依赖规则：

- `DedicatedHostGroupId` 是 MyBase 的可选属性。不挂接主机组时没有该依赖；挂接时主机组必须先存在或由同模板前置资源创建。
- 把数据源输出传入 MyBase 时可写 `{"Fn::GetAtt": ["<数据源逻辑ID>", "DedicatedHostGroupId"]}`，引用会自动形成隐式依赖。
- 无属性引用但确有顺序要求时，才对 MyBase 使用 `DependsOn`；不要为“保险”给所有资源加显式依赖。
- 数据源输出 `VpcId` 可作为 MyBase 的 `VpcId` 取值来源；`ZoneIdList` 与 MyBase 的字符串 `ZoneId` 类型不匹配，不能整体直传，先核对输出类型与官方列表选取函数。
- `Fn::GetAtt` 只能作用于已声明资源及其合法输出，不能作用于参数或伪参数。两类资源的 `Ref` 返回值均未在摘录中给出，使用前查官方定义。

## 易错边界

- `DedicatedHostGroupDesc` 是数据源输出；`DedicatedHostGroupDescription` 是 MyBase 输入属性。名称相近但不是同一字段，不能互换。
- 数据源同时存在 `CpuAllocateRation` 与 `CpuAllocationRatio`、`DiskAllocateRation` 与 `DiskAllocationRatio`、`MemAllocateRation` 与 `MemAllocationRatio`。这些拼写均为官方输出名，不要自行“纠正”。
- `HostReplacePolicy` 是主机组数据源输出，不是 ROS 的删除或替换保护策略；变更保护见 [MyBase 配置变更与既有资源保护](knowledge://clouds/aliyun/products/cddc/mybase-configuration-change.md)。
- `ECSClassList` 的多值表达是 list；`SecurityGroupId` 的多值表达是逗号分隔字符串。两者不能互相套用。
- 条件启用数据源与 MyBase 时，资源、输出与引用的条件应保持一致，避免无条件引用被条件禁用的资源。

## 最短局部示例

下例只演示“先查询主机组，再创建主机”的依赖传递，省略 MyBase 其余必填属性；实际模板必须补齐必填项，并逐字使用用户指定的逻辑 ID 与参数名：

```json
{
  "Resources": {
    "<主机组数据源逻辑ID>": {
      "Type": "DATASOURCE::CDDC::DedicatedHostGroup",
      "Properties": {"DedicatedHostGroupId": {"Ref": "<主机组ID参数名>"}}
    },
    "<MyBase逻辑ID>": {
      "Type": "ALIYUN::CDDC::MyBase",
      "Properties": {
        "DedicatedHostGroupId": {"Fn::GetAtt": ["<主机组数据源逻辑ID>", "DedicatedHostGroupId"]},
        "VpcId": {"Fn::GetAtt": ["<主机组数据源逻辑ID>", "VpcId"]}
      }
    }
  }
}
```

## 核实边界

JSON 解析、结构核对和可用的模板校验只能证明语法、必填项、引用目标与已知约束基本合法，不能证明库存、权限、配额、订单、部署结果或运行健康。云端结果须用官方控制台、API 或资源栈执行状态核实；未执行时不得宣称成功。

## 官方来源

- `ALIYUN::CDDC::MyBase`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase>
- `DATASOURCE::CDDC::DedicatedHostGroup`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup>
