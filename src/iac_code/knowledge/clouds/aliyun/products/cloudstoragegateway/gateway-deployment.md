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
