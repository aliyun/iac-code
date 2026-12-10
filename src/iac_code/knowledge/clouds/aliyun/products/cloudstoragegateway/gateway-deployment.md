# 历史资料核对稿

以下各来源保留各自的完整正文，供整合文档时逐项核对。

## 来源 `improve/ros/6cdc7921cd8f488fbff1@4a4f19b47b3a`

# 网关部署选型与配置（ALIYUN::CloudStorageGateway::Gateway）

返回产品入口：[云存储网关](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页按部署决策组织 `ALIYUN::CloudStorageGateway::Gateway` 的配置判断；字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。

## 何时采用

需要一个以 OSS 为后端、对外提供 NFS/SMB 或 iSCSI 访问的网关实例时，声明本资源创建网关；创建成功后经 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 取网关 ID。加入已有集群还是按地域新建归属，见[复用已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。

## 决策一：部署在云上还是本地（Location、Category）

- `Location` 必填，取值 `Cloud` 或 `On_Premise`（逐字一致，注意下划线）。云上网关随 VPC 网络部署；本地网关运行在用户数据中心。
- `Category` 必填，官方描述默认值 `Cloud`；摘要未枚举完整允许取值，其他取值须查官方 schema。必填属性显式写入，不因存在默认值而省略。
- 本地网关可忽略 `GatewayClass`、`VSwitchId`；`PublicNetworkBandwidth` 仅云网关支持。部署位置一旦选定，后续规格与网络字段按此适用性取舍。

## 决策二：提供文件还是块服务（Type）

- `Type` 必填，取值 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），大小写逐字一致。按应用现有访问协议选择：文件共享用 `File`，磁盘/块设备用 `Iscsi`（服务能力见[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）。

## 决策三：计费与公网带宽（PostPaid、ReleaseAfterExpiration、PublicNetworkBandwidth）

- `PostPaid` 可选布尔：`true` 按量付费，`false` 包年包月；默认 `false`。属可选项，未要求时不主动补写默认值。
- `ReleaseAfterExpiration` 可选布尔：包年包月到期是否自动释放网关，`true` 表示自动释放；`false` 的完整语义官方摘要截断，启用前查[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。
- `PublicNetworkBandwidth` 可选整数，范围 5–200，仅云网关支持，本地网关忽略；其余配置说明摘要截断，启用前查官方 schema。

## 决策四：云上网络接入（VSwitchId、SecondaryVSwitchId）

- 云网关经交换机接入网络。官方对 `VSwitchId` 有「vSwitch 必须位于同一…」的网络位置约束，摘要在此截断；启用前按官方 schema 确认完整网络/地域要求，不要凭猜测填交换机。
- `SecondaryVSwitchId` 可选，指定备用交换机。
- 非可信环境部署另有 `UntrustedEnvId`、`UntrustedEnvInstanceType` 两个可选字段；实例规格枚举摘要未提供，需要时查官方 schema。

## 命名与描述（Name、Description）

- `Name` 必填：须以字母或中文字符开头，官方摘要含 60 字符的长度约束但文本截断（最小长度与完整字符集未给出），完整命名规则以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准。
- `Description` 可选，长度 0–255。

## 最短局部片段（常见示例，占位符）

云上文件网关的 `Properties` 节选，仅示意字段组合；`Category` 取 `Cloud` 是文档默认值的常见示例，完整取值以官方 schema 为准；`GatewayClass` 云上规格枚举摘要截断，须查官方定义后填写：

```json
"Properties": {
  "Category": "Cloud",
  "Location": "Cloud",
  "Type": "File",
  "Name": "<网关名称>",
  "GatewayClass": "<规格，查官方 schema>",
  "VSwitchId": "<交换机ID>",
  "StorageBundleId": "<集群ID或引用表达式>"
}
```

## 易错边界

- 把 `Location` 写成 `On-Premise`、`Type` 写成 `file`/`ISCSI` 等变体会校验失败，枚举必须逐字。
- 本地网关照抄云网关的规格/交换机/公网带宽字段属于无效配置方向；先定 `Location` 再取舍字段。
- 属性均为 `Properties` 下顶层字段，无嵌套对象；不得凭 API/SDK 参数名推断 ROS 层级。


---

## 来源 `improve/ros/7f0e601d84914d1e8560@a9eff602f542`

# 网关部署与配置决策

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页覆盖 `ALIYUN::CloudStorageGateway::Gateway`（创建网关）的配置决策与易错边界，字段依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。所有属性均为 `Properties` 下顶层属性，无嵌套配置对象；不得凭 API/SDK 参数推断 ROS 层级。

## 按部署位置决定适用性

`Location`（必填）取 `Cloud` 或 `On_Premise`，逐字一致，决定下列可选字段的适用性：

- 本地网关（`On_Premise`）：`GatewayClass`、`VSwitchId` 可忽略；`PublicNetworkBandwidth` 不适用，不要写入。
- 云上网关（`Cloud`）：`PublicNetworkBandwidth`（integer）范围 5–200，其余配置前提在离线摘要中截断，启用前查官方文档确认；`GatewayClass`（规格）云上取值在摘要中截断，必须查官方 schema，不得猜测；`VSwitchId` 摘要含「vSwitch 必须位于同一…」的截断约束，启用前确认完整网络/地域要求。
- `SecondaryVSwitchId`（备用交换机）、`UntrustedEnvId`、`UntrustedEnvInstanceType`（非可信环境）为可选能力，不主动补写；摘要未给枚举，需要时查官方 schema。

## 命名、类别与描述

- `Name`（必填）：须以字母或中文字符开头；摘要含 60 字符的长度约束且文本截断，最小长度与完整字符集未确认，启用前查官方文档确认完整命名规则。
- `Category`（必填）：官方描述给默认值 `Cloud`，但必填属性须显式写入；摘要未枚举其 AllowedValues，不得编造取值或参数级取值列表。用户明确给出的参数取值列表按给定取值与顺序逐字写入；自行主动添加的 `AllowedValues` 仅可复用官方已给出的枚举（如 `Location` 的 `Cloud`/`On_Premise`、`Type` 的 `File`/`Iscsi`）。
- `Type`（必填）：`File` 或 `Iscsi`，大小写逐字一致。
- `Description`（可选）：长度 0–255。

## 计费与生命周期

- `PostPaid`（boolean，可选）：`true` 按量付费，`false` 包年包月（订阅）；官方默认 `false`，未要求时不主动补写。
- `ReleaseAfterExpiration`（boolean，可选）：包年包月到期后是否释放网关；`true` 自动释放，`false` 的完整语义在摘要中截断，以官方文档为准。

## 集群与地域依赖

- `ResourceRegionId`（可选）：资源所在地域 ID。未指定时必须指定 `StorageBundleId`（条件必填）；JSON 可解析不代表满足该约束，需逐项核对。
- `StorageBundleId`：可由调用方参数经 `Ref` 提供，或用 `{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}` 引用数据源输出，形成先查询后创建的隐式依赖，见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。
- 用户明确限定的属性清单若同时排除 `ResourceRegionId` 与 `StorageBundleId`，按用户清单交付，并在交付说明中提示该部署期约束未满足；不得静默添加未授权字段，也不得据此宣称模板可部署。

## 输出与最短片段

已确认输出仅 `GatewayId`，取值表达式 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}`。最短 `Resources` 片段（占位符，仅必填与条件必填属性，不证明可部署）：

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

被 `Ref` 引用的参数须在 `Parameters` 中声明；云网关的 `VSwitchId` 等网络参数实际使用前须按官方约束补齐。

## 启用前须确认的字段与易错点

摘要截断、启用前须查官方 schema/文档确认的字段：`Name` 完整命名规则、`Category` 允许值、`GatewayClass` 云上取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余配置前提。

易错：`On_Premise` 误写为 `OnPremise`/`On-Premise`、`Iscsi` 大小写错误；本地网关写入 `PublicNetworkBandwidth`；无 `ResourceRegionId` 时漏写 `StorageBundleId`；`Category` 因有默认值被误当作可省略。


---
