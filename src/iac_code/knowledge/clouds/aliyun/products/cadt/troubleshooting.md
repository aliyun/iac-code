# 确认字段与排查引用错误

资源操作分别见[创建 CADT 应用](knowledge://clouds/aliyun/products/cadt/create-application.md)与[查询 CADT 模板](knowledge://clouds/aliyun/products/cadt/query-template.md)，条件绑定见[按条件选择查询与部署](knowledge://clouds/aliyun/products/cadt/conditional-deploy.md)。

## 字段确认顺序

1. 先看产品入口与对应资源专题。
2. 涉及未覆盖字段、嵌套结构、默认值、枚举完整语义或版本差异时，查 ROS `GetResourceType`（输入完整资源类型名）或资源 schema：[Application](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)、[Template 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)。
3. 仍无法确认时，在交付说明中写明未确认，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值，也不得编造能力。

这两个资源的属性都是 `Resources.<逻辑ID>.Properties` 下的 String 标量。遇到新的嵌套字段，先确认所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；每个资源都显式给出 `Properties`。

## 引用与命名错误的定位

- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：已声明资源加上该资源输出属性列表内的属性名。两个运算符的目标集合不同，不能合并或混用；参数、伪参数不能作为 `Fn::GetAtt` 的资源。
- 报“属性不存在/输出不可用”时，先核对属性属于哪个资源的输出列表：应用与数据源的输出列表不同，不能互换。
- 报“条件未定义”时核对 `Conditions` 声明；条件不成立却仍引用资源，通常是输出漏绑同一条件。
- 名称类问题：调用方指定的逻辑 ID、参数名、输出名与引用表达式必须逐字保留，不改名、不加后缀；示例中的占位符名不构成命名建议。

## 离线校验清单

交付前回读模板文件，至少确认：

- 模板为合法 JSON，含 `ROSTemplateFormatVersion: "2015-09-01"`。
- 仅声明调用方要求的资源、参数与输出；资源类型拼写正确。
- 必填属性齐全、类型正确；枚举取值在允许范围内；使用的 `Condition` 已在 `Conditions` 中声明。
- `Ref` 目标均已声明；`Fn::GetAtt` 的资源与属性名在对应输出列表内；引用表达式逐项符合调用方要求。
- 调用方指定的逻辑 ID、参数名、输出名与模板逐字一致。
- 校验通过不代表部署、库存或权限已验证。云端校验在环境提供 ROS API 工具时用 `ValidateTemplate` 执行；离线环境只能完成本地结构校验，不得宣称已通过云端校验。
- 修改既有模板时只动授权范围内的内容，保留调用方指定的命名与未授权改动的部分，不据本页约束删除既有非目标资源。

## 工具与路径失败的处理

- `knowledge://` 是 Wiki 逻辑地址，不是文件系统路径。用文件工具读取时，映射到 iac_code 源码树 `src/iac_code/knowledge/` 下的同名相对路径（主入口对应 `src/iac_code/knowledge/clouds/aliyun/products/cadt/cadt.md`）；把 `knowledge://` 直接拼进磁盘路径会得到 `Path not found`，改用真实路径重试一次。
- `GetResourceType` 返回 `temporarily unavailable` 类临时错误：短暂等待后对同一调用重试一次；仍失败则报告临时失败并改用离线字段，不要把该 API 判定为不支持，也不要循环重试。
- 文档检索出现 DNS 解析失败（如 `Errno -3 Temporary failure in name resolution`）：说明当前环境无法联网，停止重复尝试网络类工具，直接使用离线资料；来源 URL 只记录出处，无需实际访问。
