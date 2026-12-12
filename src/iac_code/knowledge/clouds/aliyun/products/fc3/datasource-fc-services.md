# 服务列表查询（只读数据源）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

账号中已有旧版 FC 2.0 服务、不在本栈创建或修改，只需按名称前缀筛选服务并把名称列表或详情用于输出与后续引用时，用 `DATASOURCE::FC::Services`。该类型用于获取服务列表，只查询，不创建、修改或删除任何云资源，因此不要为查询顺带声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 等管理资源（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-services)）。

适用前提：服务（Service）层级仅存在于旧版 FC 2.0 体系，命名空间是 `DATASOURCE::FC`（不是 `FC3`）；FC3 函数级对象没有服务层级，不套用本查询。与[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)的分工：`DATASOURCE::FC::Aliases` 必填 `ServiceName`，查指定服务下的别名；本类型面向账号内的服务列表，没有必填属性。需要新建或修改服务时用管理资源 `ALIYUN::FC::Service`（见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)），不要用数据源替代。

## 输入约束与刷新策略

官方属性表仅两个属性，均位于 `Properties` 顶层，均可选、均允许更新，没有必填项，也没有 `ServiceName` 之类包装或定位字段：

- `Prefix`（String，可选）：名称前缀过滤，返回的服务名称必须以 `Prefix` 开头（如 `Prefix` 为 `a`，返回的名称均以 `a` 开始）；通常由调用方经 `String` 参数 `Ref` 传入，不需要过滤时省略该属性。
- `RefreshOptions`（String，可选）：资源栈更新时数据源的刷新策略，允许值仅 `Never`、`Always`，默认 `Never`（更新栈时从不刷新数据源）。选择判断：希望沿用已查询结果、避免栈更新引起输出变化时保留默认；需要栈更新时列表始终反映账号现状则显式写 `Always`（始终刷新）。默认 `Never` 下不要假设栈更新会刷新结果，仅在业务明确要求时显式写入。

不要按 FC API 请求参数习惯添加类型页未列出的字段。最短局部片段（占位符）：

```json
{
  "Type": "DATASOURCE::FC::Services",
  "Properties": {"Prefix": {"Ref": "<前缀参数>"}}
}
```

## 输出与引用

`Fn::GetAtt` 返回值：`ServiceNames`（List，服务名称列表）、`Services`（List，服务详情列表）。只需要名称时取 `ServiceNames`；需要配置详情时取 `Services` 并核对列表项字段（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-services)）：

- `Services` 列表项字段：`ServiceName`（服务名称）、`Description`、`ServiceId`、`CreatedTime`、`LastModifiedTime`、`InternetAccess`（Boolean，是否允许函数访问公网）、`LogConfig`（Map，函数日志写入所配置的日志库）、`VpcConfig`（Map，配置后函数可访问指定 VPC 资源）、`NasConfig`（Map，配置后函数可访问指定 NAS 资源）、`VendorConfig`（Map）、`TracingConfig`（Map，链路追踪集成）。各 Map 的子字段未在类型页摘要展开，需要时查官方完整定义，不要凭 FC API 返回体推断层级。
- 输出引用示例：`"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "ServiceNames"]}`。`Fn::GetAtt` 第一个元素必须是本数据源在 `Resources` 中声明的逻辑 ID，逐字一致；不要指向参数、管理资源或其他数据源。
- 这些是本数据源的输出，与 `ALIYUN::FC::Service` 管理资源的返回值（`ServiceId`、`ServiceName` 等，见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)）是两套字段，不要混用；也不要把 `ServiceNames` 写成 Aliases 数据源的 `AliasNames`。

## 易错边界

- 前缀下没有匹配服务时返回空列表，空列表不代表模板错误；不要硬编码列表索引或假定列表非空。
- 服务是否存在、读取权限、列表是否非空属账号侧事实，模板离线校验只能核对结构与引用，需由部署方在目标账号核实。
- 字段未覆盖或存疑时查该数据源官方类型页，或按完整类型名 `DATASOURCE::FC::Services` 查询资源定义，不要猜测取值或层级。
