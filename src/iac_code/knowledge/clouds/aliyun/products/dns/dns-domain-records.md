# 维护公网权威解析记录（ALIYUN::DNS::DomainRecord）

相关专题：[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)、[自定义解析线路](knowledge://clouds/aliyun/products/dns/dns-custom-line.md)。

## 何时采用

域名已托管在云解析 DNS，需要把某个主机记录指向 IP、目标域名或文本时使用。域名由输入传入（`Ref` 域名参数，或同栈新建域名资源的 `DomainName` 输出），不需要重复创建托管域、注册域名或购买付费实例。一条逻辑资源对应一条记录；多条记录声明多个资源。

## 依赖与前提

- `DomainName` 必须是已在云解析托管的域名，不含主机记录部分。
- 实际生效还取决于注册商处的权威 NS 委派、是否存在同名冲突记录、以及域名绑定套餐允许的 TTL 下限，这些都在模板之外确认。

## 会改变配置的约束

- **必填四项**：`DomainName`、`RR`、`Type`、`Value`。`RR` 是相对主机记录，解析根域填 `@` 而不是留空（官方说明：要解析 `@.example.com` 时主机记录填 `@`）；子域名填对应前缀。
- **记录类型与值配套**：`Type` 常见如 A、CNAME、TXT、MX（常见示例，完整取值见官方“解析记录类型格式”文档）；`Value` 是该类型所需的一个字符串。CNAME 的值是目标域名，不是带协议与路径的 URL；同一 `RR` 下 CNAME 与其他类型记录容易冲突，添加前先确认没有同名冲突记录。TXT 保存业务给出的原始文本，保留等号、空格等实际字符，不要擅自增删引号、转义或裁剪。
- **改类型等于重建**：`DomainName`、`Type`、`Value` 官方标注不允许更新，调整它们意味着记录重建；`RR`、`TTL`、`Line`、`Priority` 允许更新。需要换记录类型时按新增/重建规划，而不是期待原地修改。
- **可选项按需写**：`Priority` 仅 MX 使用；`TTL` 为整数秒，官方默认 600 秒，实际下限受套餐限制；`Line` 官方默认 `default`。需要特定 TTL 或默认线路时显式写入，否则不主动补默认值。
- **线路取值不是线路 ID**：`Line` 是解析线路取值（String），与 `ALIYUN::DNS::CustomLine` 输出的 `LineId` 不是同一字段；自定义线路在 `Line` 中应填什么，离线资料未给出映射，先查官方定义，不要把 `LineId` 直接填进 `Line`。

## 可引用输出与局部写法

输出属性是 `RecordId`（所创建记录的 ID），用于核对创建的记录，不能用输入域名替代。

```yaml
Resources:
  <记录逻辑ID>:
    Type: ALIYUN::DNS::DomainRecord
    Properties:
      DomainName: {Ref: <域名参数名>}
      RR: <主机记录>
      Type: <记录类型>
      Value: {Ref: <记录值参数名>}
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<记录逻辑ID>, RecordId]
```

修改已有模板时，保持其他记录的 `RR`、`Type`、`Value`、`TTL`、`Line` 与既有输出绑定不变；记录类型约束只适用于本次涉及的记录，不据此删除模板中的其他资源。

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord （英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-domainrecord）
