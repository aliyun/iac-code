# 添加委派管理员账号与字段核对

产品入口见[产品入口](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；复用、变更与迁移保护见[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)；支持范围、权限与移除影响见[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)；条件启用与被跳过输出引用处置见[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「委派管理员的条件启用与引用处置」。字段细节与可运行示例查[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)。

## 字段与输出

- 官方定义证实：`ALIYUN::ResourceManager::DelegatedAdministrator` 用于添加委派管理员账号；`AccountId` 是资源目录成员的阿里云账号 ID，`ServicePrincipal` 是可信服务标识，均为 String、必填且不允许更新。
- `Fn::GetAtt` 返回 `DelegationEnabledTime`、`AccountId`、`ServicePrincipal`。需要标识时用 `{"Fn::GetAtt": ["<LogicalId>", "AccountId"]}`，不直接引用资源自身；官方摘录未给出 `Ref` 对本资源的返回语义。
- 新建登记的 `DelegationEnabledTime` 按实例实际返回核对，不用新登记时间替代旧启用时间；逐项核对引用这三项输出的 Outputs、其他资源属性与外部固化值。

## 输入绑定

- 两个必填属性分别绑定调用方指定的专用 String 输入；两值语义不同，不互抄、不互替，也不挪用其他资源标识。
- 调用方要求「无默认值必填」时，不定义 `Default`；除调用方明确要求或官方模板参数语法列出的字段外，不为 Parameters 追加 `Required` 等额外字段。参数字段语义未核实前先查官方文档。

## 使用边界

目标组合不存在且确需由栈创建、管理，才声明本资源。复用、换成员或换可信服务、同值声明不接管等决策见迁移保护页；支持范围与权限见能力页。
