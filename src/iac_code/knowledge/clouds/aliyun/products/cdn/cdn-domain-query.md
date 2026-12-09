# 查询与复用加速域名

返回主入口：[内容分发网络 CDN](knowledge://clouds/aliyun/products/cdn/cdn.md)。本页整理用 `DATASOURCE::CDN::Domain` 复用已有加速域名、建立同栈依赖和选择输出属性的判断；完整属性定义以[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain) 为准。

## 复用已有域名还是同栈创建后查询

数据源只读，不创建也不修改域名，前提是被查询的加速域名已存在；域名不存在时查询无法成立，不要在数据源里“顺便建域名”。

- 域名在栈外已接入 CDN（控制台或其他栈创建）→ 只声明数据源，必填 `Properties.DomainName` 指定被查询域名；由调用方提供时用 `Ref` 参数接入，不要写死未经确认的域名。此时没有模板内依赖。
- 域名尚不存在 → 先用 `ALIYUN::CDN::Domain` 创建（见[创建加速域名](knowledge://clouds/aliyun/products/cdn/cdn-domain-create.md)），再决定是否用数据源读取。
- 域名由同栈资源创建，或需要输出域名资源返回值之外的属性（如 `ResourceGroupId`）→ 数据源的 `DomainName` 用 `Fn::GetAtt` 引用域名资源的 `DomainName` 返回属性，建立隐式依赖，保证查询发生在创建之后，无需额外 `DependsOn`。最短局部片段（占位符，非完整模板）：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::CDN::Domain",
  "Properties": {
    "DomainName": { "Fn::GetAtt": ["<域名逻辑ID>", "DomainName"] }
  }
}
```

只在部分环境启用查询时，把数据源与引用它的输出挂同一条件，条件不满足时二者都不生效。

## 栈更新时的刷新策略（RefreshOptions）

`RefreshOptions` 是数据源属性，不是域名资源属性，只影响栈更新时的查询刷新行为，不改变域名本身。枚举 `Always`、`Never`：`Never` 表示栈更新时从不刷新数据源资源；`Always` 的完整语义与默认值在已核实资料中未展开，使用前查官方 schema 确认。需要每次更新都读到最新配置、或希望固定首次查询结果时，据此显式选择，不要依赖未核实的默认行为。

## 输出取值从哪个对象拿

数据源 `Fn::GetAtt` 可取：`CdnType`、`CertificateConfig`、`Cname`、`DomainName`、`ResourceGroupId`、`Scope`、`Sources`、`Tags`。与 `ALIYUN::CDN::Domain`（返回 `Arn`、`Cname`、`DomainName`）对照，跨对象取属性是常见错误，取属性前逐项核对：

- `ResourceGroupId`：只能从数据源取。它是域名资源的可选输入属性，但不在其返回属性列表中，向域名资源直接取会失败——这是最常见的取错。
- `Arn`：只能对域名资源做 `Fn::GetAtt`，数据源没有该返回属性。
- `CdnType`、`CertificateConfig`、`Scope`、`Sources`、`Tags`：同样只能从数据源获取，不要向域名资源取。
- `Cname`、`DomainName`：两者均可取；同栈已有域名资源时可直接取资源侧，减少不必要的数据源。
- `CertificateConfig`、`Sources`、`Tags` 等返回值的嵌套结构在已核实资料中未覆盖，消费其子字段前用官方文档或 ROS `GetResourceType` 核实，不要凭字段名推断层级。

Outputs 按需取对应对象的已核实返回属性，且必须属于该对象的返回属性列表，两个集合不得混用。数据源实际查询结果依赖部署后的云端状态，模板结构正确不代表查询结果已验证。
