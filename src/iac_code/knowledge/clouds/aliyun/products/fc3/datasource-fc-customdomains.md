# 自定义域名列表查询（只读数据源）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

账号中已有自定义域名、不在本栈创建、修改或删除，仅需把域名名称列表或协议、证书、路由等详情经输出用于展示与后续引用，可选按名称前缀筛选时，用 `DATASOURCE::FC::CustomDomains`。官方类型页载明该类型用于获取函数服务的自定义域名列表；作为数据源仅做查询，不创建、修改或删除云资源，因此不要为查询顺带声明 `ALIYUN::FC3::CustomDomain` 或旧版 `ALIYUN::FC::CustomDomain` 等管理资源（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-customdomains)）——两者用于创建或更新单个域名的路由、证书等配置，需要管理域名本身时才声明：FC3 见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)，旧版见[旧版自定义域名配置排查](knowledge://clouds/aliyun/products/fc3/legacy-fc-customdomain.md)。

适用前提：类型名逐字使用 `DATASOURCE::FC::CustomDomains`，命名空间是 `DATASOURCE::FC`（不是 `FC3`，也不是管理资源 `ALIYUN::FC3::CustomDomain`）。类型页描述其为“函数服务的自定义域名列表”，返回详情的 `RouteConfig` 官方示例含 `ServiceName`；摘录未明示 FC 2.0/FC 3.0 归属，不要按本参考的 FC3 标题推断，面向 FC3 函数时先核对类型页与目标账号返回的路由字段，不要把 FC3 管理资源输入、旧版服务层级或本数据源返回字段互相套用。与同命名空间[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)的分工：本类型查自定义域名列表，服务列表查账号内服务，输出与过滤对象不同，不互相替代。

## 输入约束与刷新策略

官方属性表仅两个属性，均位于 `Properties` 顶层，均可选、均允许更新，没有必填项，也没有 `ServiceName` 之类定位字段（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-customdomains)）：

- `Prefix`（String，可选，允许更新）：域名名称前缀过滤，返回的域名名称必须以 `Prefix` 开头（官方示例：`Prefix` 为 `a` 时，返回名称均以 `a` 开始）；不需要过滤时省略该属性，不要主动补空字符串；调用方要求前缀时通常经 `String` 参数 `Ref` 传入并显式写入。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，允许值仅 `Never`、`Always`，默认 `Never`（更新栈时从不刷新数据源）。希望沿用已查询结果、避免栈更新引起输出变化时保留默认，不要假设栈更新会刷新；输出必须随栈更新反映账号最新域名列表时才显式写 `Always`（始终刷新），并确认业务接受输出变化。

两个属性标注“允许更新”只表示可随栈更新调整查询条件或刷新策略，不表示会修改账号中的域名；不要按 FC API 请求参数或 `ALIYUN::FC3::CustomDomain` 输入结构添加类型页未列出的字段。最短局部片段（占位符）：

```json
{
  "Type": "DATASOURCE::FC::CustomDomains",
  "Properties": {"Prefix": {"Ref": "<前缀参数>"}}
}
```

## 输出与引用

`Fn::GetAtt` 返回两个输出（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-customdomains)）：

- `DomainNames`（List）：域名名称列表。只需展示或传递域名名称时使用，如 `"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "DomainNames"]}`；列表项是名称字符串，不要按详情对象取子字段。
- `CustomDomains`（List）：自定义域名详情列表。需要协议、证书配置、路由映射或 TLS 等信息时使用；官方列出的详情字段：`DomainName`（域名）、`AccountId`（账号 ID）、`Protocol`（域名支持的协议类型，类型页列出取值 `HTTP`、`HTTP/HTTPS`）、`ApiVersion`、`CreatedTime`、`LastModifiedTime`、`CertConfig`（Map，HTTPS 证书配置）、`RouteConfig`（Map，域名访问时 Path 到函数的路由映射）、`TlsConfig`（Map，TLS 配置）。

`RouteConfig` 官方示例为 `Routes` 列表，路由项含 `FunctionName`、`Methods`、`Path`、`Qualifier`、`ServiceName`；这些是返回详情中的路由字段，不是本数据源输入属性。`CertConfig`、`RouteConfig`、`TlsConfig` 的子字段结构以官方完整定义为准，不要凭 FC API 返回体或 FC3 管理资源输入结构推断。输出属性名逐字使用 `DomainNames`、`CustomDomains`，不要写成单数或自造名称；`Fn::GetAtt` 第一个元素必须是本数据源在 `Resources` 中声明的逻辑 ID，逐字一致，不要指向参数、管理资源或其他数据源。

## 易错边界

- 前缀下没有匹配域名时返回空列表，空列表不代表模板错误；不要硬编码列表索引，也不要假定列表非空或有序。
- 域名是否存在、读取权限、列表内容与路由指向的函数是否有效属账号侧事实，模板离线校验只能核对结构与引用，需由部署方在目标账号核实。
- 默认 `RefreshOptions` 为 `Never`，栈更新不会自动反映账号现状；输出依赖最新列表时才显式写 `Always`。
- 本数据源的 `DomainNames`、`CustomDomains` 是列表输出，与 `ALIYUN::FC3::CustomDomain` 管理资源的 `DomainName` 单值返回是两套字段，不要混用；数据源只读，不能替代域名的创建、修改或删除。
- 字段未覆盖或存疑时查该数据源官方类型页，或按完整类型名 `DATASOURCE::FC::CustomDomains` 查询资源定义，不要猜测取值或层级。
