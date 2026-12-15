# 规划云上与本地网关部署

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页组织用 `ALIYUN::CloudStorageGateway::Gateway` 创建网关时的配置判断：何时选云上或本地、计费与网络怎么定、哪些字段随部署位置改变适用性。字段完整定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准。该资源的属性均为 `Properties` 下的顶层字段，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。本页只覆盖创建期配置；该资源创建后全部属性均不可更新，创建后的配置变更与既有网关保护见[Gateway 配置迁移与既有资源保护](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-config-migration.md)。

## 何时使用与依赖什么

需要为 OSS 新建 NFS/SMB 文件或 iSCSI 块访问入口时声明 Gateway；只查询已有集群改用数据源（见产品入口）。依赖两类前提：

- 网关集群：`StorageBundleId` 在 schema 中标记可选，但为条件必填——未指定 `ResourceRegionId` 时必须提供。复用已有集群可由参数 `Ref` 直供 ID，或经单数数据源的 `Fn::GetAtt` 引用（见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)）；同栈新建集群用 `ALIYUN::CloudStorageGateway::StorageBundle`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)）。集群须先于网关存在。
- 云上网络：云上部署要配置交换机 `VSwitchId`；官方描述含「vSwitch 必须位于同一…」的截断约束，启用前查官方 schema 确认完整网络/地域要求。

## 部署位置与类型先定

- `Location`（必填）：`Cloud` 部署在阿里云，`On_Premise` 部署在本地数据中心，逐字含下划线。它决定可选字段适用性：本地网关可忽略 `GatewayClass`、`VSwitchId`、`PublicNetworkBandwidth`；云网关按下文处理规格与网络。
- `Type`（必填）：`File`（文件网关）或 `Iscsi`（块网关），按应用访问方式选择，大小写逐字一致。
- `Category`（必填）：官方描述给出默认值 `Cloud`，但仍属必填，模板应显式写入；官方摘要未枚举其允许值，其他取值须查官方 schema，不得猜测。它与 `Location` 分属「网关类别」与「网关位置」两个不同必填属性：云上部署时 `Location` 取 `Cloud`，`Category` 的官方默认值也是 `Cloud`，取值相同不代表同一字段。逐属性分别显式绑定；调用方明确指定某属性的来源参数时按指定绑定，不按参数名相近或取值相同推断来源，也不互相代填。

## 改绑输入时保留既有参数约束

迁移既有模板或按调用方要求调整属性来源时，只改动明确要求的绑定表达式、条件与类型；模板中已声明的参数及其余字段值属于调用方既有定义，逐项原样保留。属性改绑到另一输入不等于原参数可删除或放宽：原参数连同 `AllowedValues` 等取值约束一并保留，即使它不再被该属性引用。取值约束往往承载已确认的部署选择——例如把 `Location` 限定为 `Cloud` 的 `AllowedValues` 固定了云上部署，删除它会把取值放宽到 `On_Premise`，随之改变 `GatewayClass`、`VSwitchId`、`PublicNetworkBandwidth` 的适用性与条件必填判断，等于改变部署语义。「不写未经核实的枚举」约束的是新增知识：`Category` 官方摘要未枚举允许值，本页不代写其完整枚举，但不据此删除调用方模板中已声明的取值约束；参数化、条件化同样不放宽既有取值约束。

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

占位符中的逻辑 ID 以调用方明确映射为准：需求把某业务名称指明「对应 CloudStorageGateway 的 Gateway、由栈新建或配置」时，该名称就是模板中的资源逻辑 ID，`Resources` 的键、`Ref` 与 `Fn::GetAtt` 的目标都逐字用它，不改用类型短名 `Gateway`，也不从输出名称反推资源逻辑 ID；调用方约定的参数命名规则（如按逻辑 ID 拼接属性原名）随之逐字沿用，输出逻辑 ID 按调用方指定另行取值。换用逻辑 ID 不改变属性与返回值清单，`Fn::GetAtt` 仍只能取 `GatewayId`，不要因逻辑 ID 不同而改取其他属性或混用另一资源（如 StorageBundle）的参数。调用方未指定逻辑 ID 时才自拟，并在全模板保持一致。

需要按参数取值启用或跳过创建网关时，Gateway 资源与引用其 `GatewayId` 的输出挂同一 `Condition`，复用模板中已声明的对应条件；条件不成立时资源不创建、输出不评估，避免引用未创建的资源。条件语法按 ROS 官方 `Conditions` 定义执行。

## 易错边界

- 逻辑 ID 误用类型短名会让参数前缀、资源键与输出引用整体错位；按上文「逻辑 ID 以调用方明确映射为准」逐项核对后再交付。
- JSON 可解析不代表满足「无 `ResourceRegionId` 时必有 `StorageBundleId`」的条件必填，需逐项核对。
- `Category` 有默认值仍必填；`PostPaid` 默认 `false` 属可选，不主动补。
- 创建入参声明为无 `Default` 的外部输入即必填：ROS 创建资源栈时对未定义默认值的参数强制要求传值，不传即报错；`Required` 属性仅影响控制台前端表单的必填显示，不参与参数验证，不能用它替代「无默认值」来表达必填，调用方未要求时不额外添加该字段（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数定义内的字段同样只按调用方要求填写：调用方限定「仅使用指定字段、不另加元数据」时，每个参数只保留 `Type` 与明确要求的 `AllowedValues`、`NoEcho`、`AssociationProperty` 等字段；`Description`、`Label` 等描述字段也属参数元数据，未被要求就不因模板惯例补写，仅在调用方明确要求时写入。交付前逐个参数对照要求清点字段集合，多写未要求的字段与漏写要求的约束同样算偏差。该规则只约束调用方限定字段范围的场景，一般模板仍可按需使用 `Description` 等描述字段。
- Gateway 的 `Name` 是网关名称；集群名称是 `ALIYUN::CloudStorageGateway::StorageBundle` 的输入 `StorageBundleName`，两个资源的输入不可互相代填。Gateway 关联集群用 `StorageBundleId`（集群 ID），不是集群名称。
- 官方描述未完整收录的字段：`Name` 完整规则、`Category` 枚举、云上 `GatewayClass` 取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余前提。用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::CloudStorageGateway::Gateway`）或上方官方资源文档查证确认，不写未经核实的取值。
