# 域名托管与复用（ALIYUN::DNS::Domain）

返回产品入口：[云解析 DNS](knowledge://clouds/aliyun/products/dns/dns.md)。

`ALIYUN::DNS::Domain` 把域名添加到云解析 DNS，建立当前账号下的托管关系（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain)）。

## 何时采用

- 域名尚未托管在云解析 DNS，且需要由本栈完成接入：声明本资源，`DomainName` 必填，是要托管的域名。
- 域名已托管：不要声明本资源，把域名名称作为字符串参数传给下游记录资源（见[添加与修改解析记录](knowledge://clouds/aliyun/products/dns/domain-records.md)）。添加解析记录不需要重复托管、注册域名或购买 DNS 套餐。
- 本资源只完成托管接入：域名注册、所有权验证与付费套餐购买都在模板外满足，创建托管域也不会自动完成注册商处的 NS 委派。

## 依赖与生效条件

- 委派核对方法：在注册商处把域名的 NS 改为云解析分配的 DNS 服务器，用 `DnsServers` 输出（该域名在云解析中的 DNS 服务器列表）与实际委派配置比对；域名所有权验证不在本资源职责内。
- 中文域名用 `PunyCode` 输出核对实际生效的 ASCII 解析域名，不要自行转写。
- 分组与归属：`GroupId`（域名分组）、`ResourceGroupId`（资源组）、`Tags`（最多 20 个）按业务需要显式设置，没有需要时不主动补齐；标签键值的完整限制见官方资源定义的 Tags 属性。
- 更换托管域名前核对官方定义的「允许更新」列：不能原地更新时按新增托管域处理，并评估既有记录的迁移，不要假定修改 `DomainName` 只是原地变更。

## 同栈下游记录怎么接

- 记录资源的 `DomainName` 需要域名字符串，不是 `DomainId`。同栈创建时让记录与托管域使用同一域名值（可共用同一个参数）。
- 托管域可用的输出清单以官方资源定义为准，只有确认存在可用输出时才用 `Fn::GetAtt` 绑定，不要虚构输出名。若托管域与记录之间没有属性引用关系，用 `DependsOn` 声明先托管、后加记录的顺序。

## 控制台参数元数据

- 表示域名的参数可在 `Parameters.<参数名>` 定义内设置 `AssociationProperty: ALIYUN::DNS::Domain::ValidateDomain`，便于在控制台选择并校验已托管域名（[DNS 资源的 AssociationProperty 取值](https://help.aliyun.com/zh/ros/dns-resources)）。
- 这是参数级控制台元数据，不是资源属性，不得写入资源 `Properties`；资源属性「不主动补齐可选默认值」的限制不适用于参数元数据。

## 易错边界

- 只创建托管域、未改注册商 NS：公网解析不会生效，模板部署成功不等于解析可用。
- 为已托管域名重复声明本资源：多余且可能与既有托管冲突，复用即可。
- 把 `DomainId` 当作域名传给记录资源的 `DomainName`。

最短局部片段（占位符，非完整模板）：

```json
{
  "<逻辑ID>": {
    "Type": "ALIYUN::DNS::Domain",
    "Properties": { "DomainName": { "Ref": "<域名参数>" } }
  }
}
```
