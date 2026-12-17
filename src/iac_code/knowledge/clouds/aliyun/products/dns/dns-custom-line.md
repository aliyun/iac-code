# 自定义解析线路（ALIYUN::DNS::CustomLine）

相关专题：[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)。

## 何时采用

需要把调用方给定的一组 IP 网段定义为一条命名线路，并关联到指定域名时使用。仅在明确要求自定义线路时声明；添加普通解析记录不需要它。本资源不创建域名、不购买解析实例，也不生成解析记录。

## 依赖与前提

- 目标域名已在云解析 DNS 托管；域名、IP 网段列表与线路名称全部由调用方提供。
- 线路创建成功不代表解析行为已按预期生效，实际解析还取决于记录如何引用线路。

## 会改变配置的约束

- **三项必填**：`DomainName`（关联域名）、`IpSegment`（IP 网段列表，长度 1–500 项）、`LineName`（线路名称）。
- **`IpSegment` 是列表不是字符串**：可用 Json 类型参数整体承接，`Ref` 传入解析后的列表并满足长度约束。列表项内部字段官方摘要未展开；需要在模板内逐项构造网段对象时先查目标官方 schema，不凭 API/SDK 参数推断 ROS 层级。
- **更新行为与其他可选属性未标注**：需要原地调整网段或线路名时先查目标资源定义确认更新行为。
- **线路 ID 与记录的 `Line` 不是同一字段**：本资源输出 `LineId`，而解析记录的 `Properties.Line` 是线路取值（String，官方默认 `default`）。自定义线路在记录 `Line` 中应填的取值，离线摘要未给出对应关系；先查官方定义（`ALIYUN::DNS::DomainRecord` 的 `Line` 与自定义线路文档），不要把 `LineId` 直接填入 `Line`。

## 可引用输出与局部写法

输出属性为 `LineId`；不要臆造 `CustomLineId`，也不要把线路名称当作线路 ID。

```yaml
Resources:
  <线路逻辑ID>:
    Type: ALIYUN::DNS::CustomLine
    Properties:
      DomainName: {Ref: <域名参数名>}
      IpSegment: {Ref: <网段列表参数名>}   # Json 参数承接列表，1–500 项
      LineName: {Ref: <线路名称参数名>}
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<线路逻辑ID>, LineId]
```

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-customline
