# 函数列表查询（只读数据源）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

账号中已有旧版 FC 2.0 服务及其下函数、均不在本栈创建或修改，需按服务名定位函数列表，可选按服务版本或别名与名称前缀筛选，把名称列表或详情列表经 `Fn::GetAtt` 用于输出与后续引用时，用 `DATASOURCE::FC::Functions`。该类型用于获取函数列表，只查询，不创建、修改或删除任何云资源，不要为查询顺带声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 等管理资源（[官方类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-functions)）。

适用前提：函数从属于服务的层级仅存在于旧版 FC 2.0 体系，命名空间是 `DATASOURCE::FC`（不是 `FC3`）；FC3 无服务层级、函数是一级实体，不套用本查询，面向 FC3 函数级对象时另行核对对应类型。与同命名空间其他只读查询的分工：[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)查账号内服务列表，[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)查指定服务下别名列表，[触发器列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-triggers.md)查指定服务与函数下触发器列表；本类型必填 `ServiceName`，查指定服务下的函数列表。需要新建或修改函数时用管理资源（旧版见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)，FC3 见[创建与配置函数](knowledge://clouds/aliyun/products/fc3/function.md)），不要用数据源替代管理动作。

## 输入约束与刷新策略

四个属性均位于 `Properties` 顶层，没有包装对象；完整属性表与可运行示例见[官方类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-functions)：

- `ServiceName`（String，必填，允许更新）：服务名称，定位要查询函数列表的目标服务，通常由调用方经 `String` 参数 `Ref` 传入；这是唯一必填项，不能用函数名、别名或 FC3 函数名替代，模板中应逐项核对已显式给出。
- `Qualifier`（String，可选，允许更新）：服务的版本或别名，需限定查询版本或别名下的函数时写入，不需要时省略；账号中该版本或别名是否存在属账号侧事实，离线无法核实。
- `Prefix`（String，可选，允许更新）：函数名称前缀过滤，返回的函数名称必须以 `Prefix` 开头（如 `Prefix` 为 `a`，返回名称均以 `a` 开始）；不需要过滤时省略，不要主动补空字符串。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，允许值仅 `Never`、`Always`，默认 `Never`（更新栈时从不刷新数据源）。希望沿用已查询结果、避免栈更新引起输出变化时不写该属性，默认 `Never` 下不要假设栈更新会刷新；需要列表在栈更新时始终反映账号现状时显式写 `Always`，仅在业务明确要求时写入。

这些“允许更新”标注只表示可随栈更新调整数据源查询条件或刷新策略，不表示会修改账号中的服务或函数。本类型没有函数名定位属性，返回的是指定服务下的函数列表，不是单函数查询；不要按 FC API 请求参数或 FC3 函数写法添加类型页未列出的字段。最短局部片段（占位符）：

```json
{
  "Type": "DATASOURCE::FC::Functions",
  "Properties": {"ServiceName": {"Ref": "<服务名参数>"}}
}
```

## 输出与引用

`Fn::GetAtt` 返回两个输出：`FunctionNames`（List，函数的名称列表）与 `Functions`（List，函数详情列表）。只需要名称时取 `FunctionNames`，如 `"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "FunctionNames"]}`；需要运行时、内存、入口等详情时取 `Functions`。`FunctionNames` 的列表项是名称字符串，`Functions` 的列表项是详情对象，两个输出的取值方式不要交叉套用。两个输出属性名与官方返回属性逐字一致，不要写成单数或自造名称；`Fn::GetAtt` 第一个元素必须是本数据源在 `Resources` 中声明的逻辑 ID，逐字一致，不要指向参数、管理资源或其他数据源。

`Functions` 列表项字段以官方类型页为准（[官方类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-functions)）：`FunctionName`（函数名称）、`FunctionId`（函数 ID，官方标注全网唯一）、`Description`、`Runtime`（函数运行语言环境；官方页以常见示例列出 Node.js、Python 3、Java、PHP、.NET Core、Go、Custom Runtime、Custom Container 等并链接运行环境说明，取值随产品演进，不要当完整枚举或校验白名单）、`Handler`（执行入口，格式与语言相关）、`Timeout`、`Initializer`、`InitializationTimeout`、`CodeSize`（代码包大小，单位 Byte）、`CodeChecksum`（代码包 CRC-64 值）、`MemorySize`（内存规格，64 MB 的倍数）、`GpuMemorySize`（GPU 虚拟内存）、`EnvironmentVariables`（Map，函数环境变量）。完整字段与各字段约束以官方类型页为准，不要凭 FC API 返回体推断字段或层级；本数据源输出与 `ALIYUN::FC::Function` 管理资源的返回值是两套字段，不要混用，服务名本身来自输入参数，不要把管理资源返回值当作本数据源输出。

## 易错边界

- 必填 `ServiceName` 缺失属模板结构问题，静态核对时应逐项确认；服务是否存在、其下是否有函数、读取权限与列表内容属账号侧事实，离线校验只能核对结构与引用，需由部署方在目标账号核实。
- 服务下、前缀或版本、别名条件下没有匹配函数时返回空列表，空列表不代表模板错误；不要硬编码列表索引或假定列表非空、有序。
- 刷新策略默认 `Never`，栈更新不会自动反映账号现状；输出依赖最新列表时才显式写 `Always`，并确认业务接受栈更新引起的变化。
- 只查询不管理：查询结果用于输出或后续引用；需要创建、修改或删除服务或函数时另行声明对应管理资源，不要把数据源输出当作管理资源返回值。
- 与其他旧版数据源分工：`DATASOURCE::FC::Services` 无必填定位字段，查账号内服务；`DATASOURCE::FC::Aliases` 必填 `ServiceName`，查单服务别名；`DATASOURCE::FC::Triggers` 必填 `ServiceName`+`FunctionName`，查触发器；本类型必填 `ServiceName`，查函数列表，不要为函数列表查询补函数名定位字段。
- 字段未覆盖或存疑时查该数据源官方类型页，或按完整类型名 `DATASOURCE::FC::Functions` 查询资源定义，不要猜测取值或层级。
