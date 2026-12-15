# 域名接入托管与分组管理（ALIYUN::DNS::Domain、ALIYUN::DNS::DomainGroup）

相关专题：[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)、[查询账号已有域名](knowledge://clouds/aliyun/products/dns/dns-domains-datasource.md)、[选购付费解析实例](knowledge://clouds/aliyun/products/dns/dns-instance-edition.md)。

## 何时采用

- **新增托管域名**：域名尚未在云解析 DNS 托管时声明 `ALIYUN::DNS::Domain`；已托管的域名直接传参数，不要重复声明。
- **归类管理**：需要按业务归类域名时声明 `ALIYUN::DNS::DomainGroup` 新建分组。分组只创建分组，不新增托管域名、不添加解析记录、不购买实例；仅添加记录或只读查询已有域名都不需要分组。
- 只想盘点账号里已有哪些域名，用只读数据源而不是这两个资源。

## 依赖与前提

- 域名所有权与注册商处的 NS 委派是模板之外的操作：`ALIYUN::DNS::Domain` 输出的 `DnsServers` 是解析系统分配的 DNS 列表，把注册商的 NS 改成这些值需要另行完成，模板无法执行或验证委派，因此“资源创建成功”不等于解析已生效。
- 分组与域名是两个对象：先有分组 ID，才能把域名归入该分组。

## 会改变配置的约束

- **域名侧**：`DomainName` 必填且不允许更新（换域名即换对象）；`GroupId`（分组 ID）、`ResourceGroupId`（资源组 ID）可选；`Tags` 最多 20 个标签。
- **分组侧**：官方摘要只列出 `GroupName` 一个属性，未给出长度/字符约束与允许更新标记；需要这些细节或其他可选属性时查目标官方 schema，不凭 API/SDK 参数推断 ROS 层级。
- **名称与 ID 不要混用**：分组的输入是 `GroupName`（名称），输出是 `GroupId`（ID）；`ALIYUN::DNS::Domain` 的输出里也有 `GroupName`，那是该域名所属分组的名称，与分组资源的输入同名但语义不同。把域名归入分组、或按分组过滤查询，用的都是分组 ID。
- **条件创建时的下游依赖**：若分组按条件创建，引用其 `GroupId` 的下游对象（`Domain.GroupId`、数据源的 `GroupId` 过滤）需要与之保持一致的条件，或在条件不成立时改用调用方提供的已有分组 ID，避免引用未创建的对象。

## 可引用输出与衔接

- `ALIYUN::DNS::Domain`：`DomainId`、`DomainName`、`GroupId`、`GroupName`、`PunyCode`（仅中文域名返回）、`DnsServers`、`Arn`。同栈先建域名再加记录时，记录的 `DomainName` 可用 `Fn::GetAtt` 取该资源的 `DomainName`。
- `ALIYUN::DNS::DomainGroup`：`GroupId`。不要臆造 `DomainGroupId`，也不要把输入的分组名称当作 ID。

```yaml
Resources:
  <分组逻辑ID>:
    Type: ALIYUN::DNS::DomainGroup
    Properties:
      GroupName: {Ref: <分组名称参数名>}
  <域名逻辑ID>:
    Type: ALIYUN::DNS::Domain
    Properties:
      DomainName: {Ref: <域名参数名>}
      GroupId: {Fn::GetAtt: [<分组逻辑ID>, GroupId]}
```

## 控制台参数关联

域名输入参数可设置 `AssociationProperty: ALIYUN::DNS::Domain::ValidateDomain`（官方说明为检验 DNS 域名可用性），其 `AssociationPropertyMetadata` 支持 `RegionId`（默认为资源栈所属地域）与 `DomainType`。这两个键写在 `Parameters` 下对应参数的定义内、与 `Type` 同级，不属于 `Resources`，也不是模板顶层 `Metadata`；普通文本参数用 `AssociationProperty: String`。是否写入按实际需要，不主动添加未要求的元数据。

## 来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domaingroup#concept-268243
- DNS 资源清单：https://help.aliyun.com/zh/ros/dns-resources
