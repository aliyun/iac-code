# 服务别名查询（只读数据源）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

服务已存在且不在本栈创建、只需读取其别名名称列表用于输出或后续引用时，用 `DATASOURCE::FC::Aliases`。它只查询，不创建、修改或删除别名，也不改动服务与函数，因此不要为查询声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 等管理资源。需要新建别名、改指向版本或配置灰度分流时，用管理资源 `ALIYUN::FC::Alias`，见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)。命名空间是 `DATASOURCE::FC`（不是 `FC3`），按 `ServiceName` 定位，属旧版 FC 2.0 体系；FC3 没有 Service 层级，面向 FC3 函数级对象时另行核对对应数据源类型，不要套用本类型字段（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)）。

## 输入约束

三个属性均在 `Properties` 顶层，没有包装对象，也没有函数名属性：

- `ServiceName`（String）：唯一必填项，通常由调用方经 `String` 参数 `Ref` 传入；摘要未列长度限制，需要精确边界查官方类型页。
- `Prefix`（String，可选）：名称前缀过滤，返回的别名名称必须以 `Prefix` 开头；不需要过滤时不写。
- `RefreshOptions`（String，可选）：栈更新时的刷新策略，允许值仅 `Always`、`Never`，默认 `Never`（更新栈时不刷新）。

不要按 FC3 的 `FunctionName` 习惯或 FC API 请求参数添加属性表未列出的字段；可选属性只在业务明确要求时写入。

最短局部片段（占位符）：

```json
{
  "Type": "DATASOURCE::FC::Aliases",
  "Properties": {"ServiceName": {"Ref": "<服务名参数>"}}
}
```

## 输出与易错边界

`Fn::GetAtt` 返回值：`AliasNames`（别名名称列表）、`Aliases`（别名详情列表）。只需要名称时用 `AliasNames`，如 `"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "AliasNames"]}`；`Aliases` 列表项内部字段未在摘要展开，需要其中字段先查官方类型页，不要凭 FC API 返回体推断。需要服务名本身时 `Ref` 入参，不要把管理资源返回值（如 `ServiceId`）当作本数据源输出。

服务是否存在、读取权限、列表是否非空属账号侧事实，离线校验只能核对结构与引用；输出为空列表不代表模板错误，不要硬编码列表索引或假定非空。字段未覆盖时查该数据源官方类型页，或按完整类型名 `DATASOURCE::FC::Aliases` 查询资源定义。
