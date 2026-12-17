# 用 ROS 创建与查询加速域名

本页覆盖在 ROS 原生模板中创建加速域名（`ALIYUN::CDN::Domain`）与只读查询已有域名（`DATASOURCE::CDN::Domain`）的选型、依赖引用和易错边界；回源业务配置见[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)，接入切换与缓存运维见[接入切换与缓存运维](knowledge://clouds/aliyun/products/cdn/access-cache.md)。其他 CDN 资源类型使用前查官方资源目录。

## 何时创建、何时查询

- 新接入加速域名：用 `ALIYUN::CDN::Domain` 创建，必填 `CdnType`（业务类型）与 `DomainName`（加速域名）（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb)）。创建资源不会切换用户流量，仍需将域名解析到返回的 `Cname`（见[接入切换与缓存运维](knowledge://clouds/aliyun/products/cdn/access-cache.md)）。
- 复用已有域名：用 `DATASOURCE::CDN::Domain` 按必填 `DomainName` 只读查询，不创建、不修改域名（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain)）。被查询域名必须已存在：可以是栈外已有域名，或同一模板中由域名资源创建的域名；域名不存在时查询无法成立。纯查询栈只声明数据源即可，不必创建域名资源。数据源返回反映查询时的云端状态，模板结构校验不能确认域名已存在或权限就绪。
- 同栈查询刚创建的域名：数据源的 `Properties.DomainName` 用 `Fn::GetAtt` 引用域名资源的 `DomainName` 返回属性，形成隐式依赖，使查询在创建之后执行，无需额外 `DependsOn`；直接查询栈外域名则无模板内依赖。
- 栈更新时是否重新查询由数据源 `RefreshOptions` 决定：Schema `AllowedValues` 为 `Always`、`Never`，`Never` 表示栈更新时从不刷新；`Always` 的完整语义与默认值以[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain)为准。需要最新云端状态时不要假定数据源会自动刷新。它是数据源专属属性，不是域名资源的属性。

## 会改变配置结论的属性

只列影响设计、配置或排查的属性；其余可选属性与完整嵌套结构查[ALIYUN::CDN::Domain 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb)或 ROS `GetResourceType`（`ResourceType` 传对应类型），不推断缺失细节、不填入未经核实的取值。

- `CdnType`（必填）：Schema 枚举为 `web`（图片与小文件）、`download`（大文件）、`video`（音视频点播）、`liveStream`，必须取枚举内值，不能填写枚举外的字符串；`liveStream` 的业务说明以官方文档为准。
- `DomainName`（必填）：支持以 `.` 开头的泛域名，官方示例格式如 `.a.com`。
- `Scope`：加速区域。官方资源文档列出 `domestic`（默认，仅中国内地）、`overseas`（全球，不含中国内地）、`global`（全球）；取值以当前官方定义为准。业务要求非默认区域时必须显式配置。
- `OriginServers` 与 `Sources`：都设置回源地址，同时配置时 `OriginServers` 优先级更高；类型分别为 list（最多 20 项）与 string，不得互相套用结构。列表项内部字段与内部格式以官方 schema 为准，不凭 API/SDK 参数推断嵌套。回源地址虽在 Schema 中可选，却是加速域名生效的业务必需配置，不能因属性可选而省略；源站选择、条件分流与 HOST 见[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。
- `ResourceGroupId`：可选输入，留空时系统自动填入默认资源组 ID。注意它不在该资源的输出属性中（见下节）。
- `Tags`：创建时最多 20 个，每项含 `Key`（必填）与 `Value`。
- `TopLevelDomain`：仅白名单用户可配置，普通模板不要主动填写。
- `CheckUrl`：健康检查 URL，按源站健康检查需要配置。
- 未要求时不为补齐默认值而主动写入可选属性；用户明确指定的取值即使等于服务默认值，也要显式写入对应属性。

## 输出差异与易错点

- `ALIYUN::CDN::Domain` 的 `Fn::GetAtt` 返回属性：`Arn`、`Cname`、`DomainName`。
- `DATASOURCE::CDN::Domain` 的 `Fn::GetAtt` 返回属性：`CdnType`、`CertificateConfig`、`Cname`、`DomainName`、`ResourceGroupId`、`Scope`、`Sources`、`Tags`。
- `ResourceGroupId` 是域名资源的可选输入，但不在其返回属性中；需要输出资源组时从数据源取，不要对域名资源直接 `Fn::GetAtt` 该属性。同理 `CdnType`、`Scope`、`Sources`、`Tags`、`CertificateConfig` 只能从数据源取，`Arn` 只能从域名资源取；`Cname`、`DomainName` 两者均可。取属性前先核对对象类型，不得跨类型混用。
- 跨资源传递域名用已核实的 `Fn::GetAtt` 取 `DomainName`；域名资源的 `Ref` 返回值以官方资源定义为准，未经核实不要假定其语义。
- 数据源返回属性中 `CertificateConfig`、`Sources`、`Tags` 等的嵌套结构使用前查 `GetResourceType`。

## 最短局部片段

仅示意同栈依赖与输出去向（占位符，非完整模板；可选属性按业务需要补充）：

```json
{
  "Resources": {
    "<域名逻辑ID>": {
      "Type": "ALIYUN::CDN::Domain",
      "Properties": {
        "CdnType": { "Ref": "<业务类型参数>" },
        "DomainName": { "Ref": "<域名参数>" }
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::CDN::Domain",
      "Properties": {
        "DomainName": { "Fn::GetAtt": ["<域名逻辑ID>", "DomainName"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "ResourceGroupId"] } }
  }
}
```

模板结构、参数与条件的通用规则见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

官方来源：[ALIYUN::CDN::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb)、[DATASOURCE::CDN::Domain](https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain)。
