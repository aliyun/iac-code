# 层与依赖复用

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

把公共依赖、自定义运行时或工具库打包供多个函数复用、避免每个代码包重复携带时使用层。先确认命名空间：旧版体系用 `ALIYUN::FC::Layer`；FC3 用 `ALIYUN::FC3::LayerVersion`（层版本）。业务明确指定旧版类型时照用，不要替换类型；两套体系字段不可混用。

## ALIYUN::FC::Layer（旧版层）

层资源独立声明，创建层不需要为其声明 Service（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)）。必填三项，均在 `Properties` 顶层：

- `LayerName`（String）：长度 1~64 且匹配 `^[a-zA-Z][_a-zA-Z0-9-]+$`（[ROS CDK 校验](https://www.npmjs.com/package/@alicloud/ros-cdk-fc/v/1.15.0)）——以字母开头，其后至少一个字母/数字/下划线/短划线，单个字母不匹配，实际至少两个字符。参数类型不替代资源约束。
- `CompatibleRuntime`（List）：至少 1 项（`Length.Min = 1`），单个运行时也要写成列表。官方文档常见示例有 `nodejs12`、`nodejs10`、`nodejs8`、`nodejs6`、`python3`，取值随产品演进，写入前以官方 Schema 与目标函数运行时为准，不要凭记忆扩充枚举。
- `Code`（Map）：子字段均为 String——`Code.ZipFile`（ZIP 包 Base64）或成对的 `Code.OssBucketName`+`Code.OssObjectName`（必须同时指定）。`ZipFile` 优先级高于 OSS 组合，同时提供时取 `ZipFile`，不要靠双写表达“备选”。三个子字段各自标注非必填，但 `Code` 本身必填，至少提供一种来源，且不要添加官方未列出的子字段。

`Description` 可选，业务未要求时不写。代码包由调用方预先准备，模板只引用位置或内联内容；可读性、运行时兼容性、层能否被目标函数加载属账号侧与运行时事实。

`Fn::GetAtt` 返回值：`Arn`、`LayerName`、`Version`。把层交给函数或输出时通常取 `Arn`；层版本随每次发布递增，不要在模板中硬编码版本号。函数侧层引用是函数资源的属性（FC3 为 `ALIYUN::FC3::Function` 的 `Properties.Layers`），列表项格式以函数官方 Schema 为准，不要用层资源输入字段替代；旧版层与 FC3 函数的跨版本挂接兼容性未离线核实，以官方文档为准。

参数写法：`Code`、`CompatibleRuntime` 由调用方提供时可声明 `Json` 参数并 `Ref` 整体引用（官方示例即此写法），仍受上述组合约束；`NoEcho` 是参数定义内的可选掩码属性（[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），按业务要求设置。

## ALIYUN::FC3::LayerVersion（FC3 层版本）

FC3 命名空间下创建层版本的类型（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-layerversion)）。必填仅 `LayerName`（String，不允许更新）；`Code`（Map，子字段 `ZipFile`、`Checksum`、`OssBucketName`、`OssObjectName`）、`CompatibleRuntime`（List，长度 0~20）、`Description`、`License`（许可协议）、`Acl`（String，访问权限，1 公开、0 私有，默认私有）均为可选；除 `Acl` 允许更新外，其余属性均标注不允许更新。

`Fn::GetAtt`：`LayerName`、`Version`、`LayerVersionArn`（格式 `acs:fc:{region}:{accountID}:layers/{layerName}/versions/{layerVersion}`）、`CodeSize`（代码包字节数）、`CompatibleRuntime`、`Description`、`CreateTime`、`License`、`Acl`。

与旧版层的关键差异：输出名是 `LayerVersionArn` 而不是 `Arn`；`Code` 与 `CompatibleRuntime` 非必填；不要套用旧版层的必填规则与名称正则，代码来源组合规则以本类型官方页为准。函数侧层引用仍写在 `ALIYUN::FC3::Function` 的 `Properties.Layers`，格式以函数官方 Schema 为准。
