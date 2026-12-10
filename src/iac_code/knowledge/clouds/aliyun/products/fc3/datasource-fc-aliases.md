# 查询旧版 FC 服务别名

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。`DATASOURCE::FC::Aliases` 按服务名只读查询已有别名，适用于盘点名称或向栈内输出查询结果，不创建、修改或删除别名。

## 查询还是管理

只需读取别名时使用本数据源，不为查询重复声明 `ALIYUN::FC::Service` 或 `ALIYUN::FC::Function`。目标 Service 须在目标账号、地域中存在，调用方须具备读取权限；这些账号侧事实不能由模板校验证明。

本类型属于 `DATASOURCE::FC`，以 `ServiceName` 定位，不接收 `FunctionName`。FC3 没有 Service 层级，面向 FC3 函数级对象时须另查对应数据源，不能套用本类型。需要切换别名主版本时，管理操作见[旧版别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)，查询结果不能代替 Alias 更新。

## 过滤与刷新怎样选择

- `ServiceName` 是必填 String，位于资源 `Properties` 顶层。已核对摘要未列其长度或字符边界，需要精确限制时查官方类型页。
- 可选 `Prefix` 按别名名称前缀过滤；不需要过滤时不写，也不为“查不到结果”预设名称或数量。
- 可选 `RefreshOptions` 控制栈更新时是否刷新，允许值为 `Always`、`Never`；`Never` 表示栈更新时不刷新。已核对摘要未确认默认值，未明确要求时不要猜补。

不要把 FC API/SDK 请求参数或 FC3 的字段习惯添加为 ROS 属性。完整定义与示例见[DATASOURCE::FC::Aliases Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)。

## 读取结果时避免什么假设

`Fn::GetAtt` 可读取 `AliasNames`（名称列表）或 `Aliases`（详情列表）。只需名称时使用前者；详情项内部字段未在已核对摘要中展开，使用前先查官方定义，不按 FC API 返回体推断层级。

别名数量、顺序和是否存在由账号现状决定，不应硬编码列表索引或预设列表非空。空列表本身不等于模板结构错误，但也不能据此证明服务配置符合预期。需要服务名时沿用查询输入，不把 Service 管理资源的 `ServiceId` 等输出当成本数据源输出。
