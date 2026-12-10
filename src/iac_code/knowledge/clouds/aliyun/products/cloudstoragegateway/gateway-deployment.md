# 网关部署与配置决策

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页覆盖 `ALIYUN::CloudStorageGateway::Gateway`（创建网关）的配置决策与易错边界，字段依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。所有属性均为 `Properties` 下顶层字段，无嵌套配置对象或列表项；不得凭 API/SDK 参数名推断 ROS 层级。

## 何时采用

需要一个以 OSS 为后端、对外提供 NFS/SMB 或 iSCSI 访问的网关实例时声明本资源；创建成功后经 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 取网关 ID，官方输出仅此一项。加入已有集群还是同栈新建集群，见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。

## 必填属性与类别

必填四项（均 string）：`Category`、`Location`、`Name`、`Type`，须显式写入或引用参数，不因存在默认值而省略。

- `Category`：官方描述给默认值 `Cloud`，但仍必填；摘要未枚举完整 AllowedValues，`Cloud` 只是文档默认值的常见示例，不是完整枚举，其他取值须查官方 schema，不得臆造取值或参数级取值列表。

## 决策一：部署位置（Location）

- 取值 `Cloud`（云上，随 VPC 网络部署）或 `On_Premise`（本地数据中心），逐字一致，注意下划线。
- 位置决定可选字段适用性：本地网关可忽略 `GatewayClass`、`VSwitchId`；`PublicNetworkBandwidth` 仅云网关支持，本地网关不适用、不要写入。先定位置，再取舍规格与网络字段。

## 决策二：服务类型（Type）

- 取值 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），大小写逐字一致。按应用现有访问协议选择：文件共享用 `File`，磁盘/块设备用 `Iscsi`（服务能力见[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）。

## 云上规格与网络

- `GatewayClass`（可选）：网关规格。本地网关可忽略；云上取值在官方摘要中截断，必须查官方 schema 后填写，不得猜测。
- `VSwitchId`（可选）：交换机 ID。本地网关可忽略；官方含「vSwitch 必须位于同一…」的截断约束，启用前按官方 schema 确认完整网络/地域要求，不要凭猜测填交换机。
- `SecondaryVSwitchId`（可选）：备用交换机 ID。
- `PublicNetworkBandwidth`（可选 integer）：公网带宽，范围 5–200，仅云网关支持；其余配置前提摘要截断，启用前查官方 schema。
- `UntrustedEnvId`、`UntrustedEnvInstanceType`（可选）：非可信环境部署能力；实例规格枚举摘要未提供，需要时查官方 schema。未要求时不主动补写。

## 命名与描述

- `Name`（必填）：须以字母或中文字符开头；摘要含 60 字符的长度约束但文本截断（最小长度与完整字符集未确认），完整命名规则以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准。
- `Description`（可选）：长度 0–255。

## 计费与生命周期

- `PostPaid`（可选 boolean）：`true` 按量付费，`false` 包年包月（订阅）；官方默认 `false`。属可选项，未要求时不主动补写默认值；用户明确指定的计费模式即使等于默认值也显式写入。
- `ReleaseAfterExpiration`（可选 boolean）：包年包月到期后是否释放网关；`true` 自动释放，`false` 的完整语义摘要截断，启用前查官方文档，不得据摘录推断。

## 集群与地域依赖

- `ResourceRegionId`（可选）：资源所在地域 ID。
- `StorageBundleId` 在 schema 中标记可选，实为条件必填：未指定 `ResourceRegionId` 时必须提供。与数据源恒必填输入的区别、参数直供与同栈引用两种写法见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。
- 用户明确限定的属性清单若同时排除 `ResourceRegionId` 与 `StorageBundleId`，按用户清单交付，并在交付说明中提示该部署期约束未满足；不得静默添加未授权字段，也不得据此宣称模板可部署。

## 配置校验与启用前待核对清单

交付前逐项核对（通用离线核验口径、参数命名与 `AllowedValues` 写法规则见[模板核验与元数据查询](knowledge://clouds/aliyun/products/cloudstoragegateway/schema-verification.md)）：

1. 必填属性齐全：`Category`、`Location`、`Name`、`Type` 均为 string，显式提供；`Category` 不因有默认值被省略。
2. 枚举逐字一致：`Location` 的 `Cloud`/`On_Premise`、`Type` 的 `File`/`Iscsi`；写成 `OnPremise`、`On-Premise`、`file`、`ISCSI` 等变体会校验失败。
3. 未写 `ResourceRegionId` 时已提供 `StorageBundleId`。
4. 范围与长度：`PublicNetworkBandwidth` 5–200（仅云网关）、`Description` 0–255。
5. 本地网关未写入云上专用字段；云网关的 `GatewayClass`、`VSwitchId` 已按官方约束填写。
6. 输出只用 `GatewayId`，不得套用其他类型的输出清单；参数级 `AllowedValues` 仅复用官方已给出的枚举，不把官方未枚举的取值写成校验白名单。

摘要截断、启用前须查官方 schema/文档确认的字段：`Name` 完整命名规则、`Category` 允许值、`GatewayClass` 云上取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余配置前提。

## 最短局部片段（占位符）

仅必填与条件必填属性，不代填可选默认值，不证明可部署；被 `Ref` 引用的参数须在 `Parameters` 中声明，云网关的 `GatewayClass`、`VSwitchId` 等字段实际使用前按官方约束补齐：

```json
{
  "<网关逻辑ID>": {
    "Type": "ALIYUN::CloudStorageGateway::Gateway",
    "Properties": {
      "Category": {"Ref": "<类别参数>"},
      "Location": {"Ref": "<位置参数>"},
      "Name": {"Ref": "<名称参数>"},
      "Type": {"Ref": "<类型参数>"},
      "StorageBundleId": {"Ref": "<集群ID参数>"}
    }
  }
}
```

## 易错边界

- 枚举误写会校验失败：`On_Premise` 写成 `OnPremise`/`On-Premise`、`Iscsi` 大小写错误等变体都不合法。
- 本地网关照抄云网关的规格/交换机/公网带宽字段属于无效配置方向。
- `Category` 因有默认值被误当作可省略；无 `ResourceRegionId` 时漏写 `StorageBundleId`，离线语法检查发现不了，部署期才失败。
