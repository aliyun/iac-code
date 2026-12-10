# 规划云上与本地网关部署

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页组织用 `ALIYUN::CloudStorageGateway::Gateway` 创建网关时的配置判断：何时选云上或本地、计费与网络怎么定、哪些字段随部署位置改变适用性。字段完整定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准。该资源的属性均为 `Properties` 下的顶层字段，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 何时使用与依赖什么

需要为 OSS 新建 NFS/SMB 文件或 iSCSI 块访问入口时声明 Gateway；只查询已有集群改用数据源（见产品入口）。依赖两类前提：

- 网关集群：`StorageBundleId` 在 schema 中标记可选，但为条件必填——未指定 `ResourceRegionId` 时必须提供。复用已有集群可由参数 `Ref` 直供 ID，或经单数数据源的 `Fn::GetAtt` 引用（见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)）；同栈新建集群用 `ALIYUN::CloudStorageGateway::StorageBundle`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)）。集群须先于网关存在。
- 云上网络：云上部署要配置交换机 `VSwitchId`；官方描述含「vSwitch 必须位于同一…」的截断约束，启用前查官方 schema 确认完整网络/地域要求。

## 部署位置与类型先定

- `Location`（必填）：`Cloud` 部署在阿里云，`On_Premise` 部署在本地数据中心，逐字含下划线。它决定可选字段适用性：本地网关可忽略 `GatewayClass`、`VSwitchId`、`PublicNetworkBandwidth`；云网关按下文处理规格与网络。
- `Type`（必填）：`File`（文件网关）或 `Iscsi`（块网关），按应用访问方式选择，大小写逐字一致。
- `Category`（必填）：官方描述给出默认值 `Cloud`，但仍属必填，模板应显式写入；官方摘要未枚举其允许值，其他取值须查官方 schema，不得猜测。

## 计费决策

- `PostPaid`（可选，boolean）：`true` 按量付费，`false` 包年包月；官方默认 `false`。需求未明确要求时不主动补写。
- `ReleaseAfterExpiration`（可选，boolean）：包年包月到期后是否释放网关，`true` 自动释放；`false` 的完整语义官方描述未完整收录，启用前查官方文档确认。

## 网络与规格（云网关）

- `GatewayClass`（可选）：网关规格。本地网关可忽略；云上部署的要求与规格取值官方描述未完整收录，启用前必须查官方 schema，不得猜测枚举。
- `VSwitchId`（可选）：交换机 ID，本地网关可忽略；`SecondaryVSwitchId` 为备用交换机 ID。
- `PublicNetworkBandwidth`（可选，integer）：公网带宽，范围 5–200；仅云网关支持，本地网关忽略；其余配置前提官方描述未完整收录。

## 命名、描述与其他字段

- `Name`（必填）：须以字母或中文字符开头，官方描述含 60 字符长度约束；最小长度与允许字符集未完整收录，完整命名规则以官方文档为准。
- `Description`（可选）：长度 0–255。
- `UntrustedEnvId`/`UntrustedEnvInstanceType`（可选）：非可信环境 ID 与实例规格，官方摘要未给规格枚举，需要时查官方 schema。

## 最小依赖片段

同栈先查已有集群再建网关时的 `Resources` 局部片段（占位符替换为实际名称并逐字保留；被 `Ref` 引用的参数须在 `Parameters` 中声明）：

```json
{
  "<网关逻辑ID>": {
    "Type": "ALIYUN::CloudStorageGateway::Gateway",
    "Properties": {
      "Category": {"Ref": "<类别参数>"},
      "Location": {"Ref": "<位置参数>"},
      "Name": {"Ref": "<名称参数>"},
      "Type": {"Ref": "<类型参数>"},
      "StorageBundleId": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}
    }
  }
}
```

输出网关 ID 用 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}`；`GatewayId` 是该资源唯一的官方输出属性。片段只含必填与条件必填属性，不代填可选默认值，仅演示引用结构，不证明可部署；云网关实际使用前还须按官方约束补齐网络字段。

## 易错边界

- JSON 可解析不代表满足「无 `ResourceRegionId` 时必有 `StorageBundleId`」的条件必填，需逐项核对。
- `Category` 有默认值仍必填；`PostPaid` 默认 `false` 属可选，不主动补。
- 官方描述未完整收录的字段：`Name` 完整规则、`Category` 枚举、云上 `GatewayClass` 取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余前提。用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::CloudStorageGateway::Gateway`）或上方官方资源文档查证确认，不写未经核实的取值。
